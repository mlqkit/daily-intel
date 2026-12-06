"""采集调度：拉取各数据源并落库（幂等 upsert + 去重）。"""

import logging
from datetime import datetime, timedelta

from sqlalchemy import delete
from sqlalchemy.orm import Session

from ..db import SessionLocal
from ..models import (
    Deal,
    FuelPrice,
    GoldMinute,
    GoldPoint,
    GoldPrice,
    NewsFlash,
    PricePoint,
    QuoteSnapshot,
    RssArticle,
    RssSource,
)
from ..utils.timeutil import now
from .collectors import deals, flash, fuel, gold_cn, kline, quotes
from .collectors import rss as rss_collector
from .dedupe import fingerprint, is_duplicate_title

log = logging.getLogger("collector")

KLINE_STORE_SYMBOLS = {"XAU", "OIL", "CL"}
DEAL_DEDUPE_DAYS = 30


def _collect_flash(db: Session) -> int:
    items = flash.fetch_flashes()
    ids = [i["external_id"] for i in items]
    existing = {
        row[0]
        for row in db.query(NewsFlash.external_id).filter(NewsFlash.external_id.in_(ids)).all()
    }
    new = [NewsFlash(**i) for i in items if i["external_id"] not in existing]
    db.add_all(new)
    db.commit()
    return len(new)


def _collect_deals(db: Session) -> int:
    """跨源去重：external_id 去重 + 指纹去重 + 近似标题兜底。"""
    items = deals.fetch_deals()
    if not items:
        return 0

    since = now() - timedelta(days=DEAL_DEDUPE_DAYS)
    recent = (
        db.query(Deal.external_id, Deal.fingerprint, Deal.title)
        .filter(Deal.created_at >= since)
        .all()
    )
    known_ids = {r[0] for r in recent}
    known_fps = {r[1] for r in recent if r[1]}
    known_titles = [r[2] for r in recent]

    added = 0
    for item in items:
        fp = fingerprint(item["title"], item.get("price"))
        if item["external_id"] in known_ids or fp in known_fps:
            continue
        if any(is_duplicate_title(item["title"], t) for t in known_titles):
            continue
        db.add(Deal(**item, fingerprint=fp))
        known_ids.add(item["external_id"])
        known_fps.add(fp)
        known_titles.append(item["title"])
        added += 1

    db.commit()
    return added


def _collect_quotes(db: Session) -> int:
    items = quotes.fetch_quotes()
    for item in items:
        symbol = item.pop("symbol")
        row = db.query(QuoteSnapshot).filter_by(symbol=symbol).one_or_none()
        if row is None:
            db.add(QuoteSnapshot(symbol=symbol, **item))
        else:
            for key, value in item.items():
                setattr(row, key, value)
            row.updated_at = now()
    db.commit()
    return len(items)


def _collect_kline(db: Session) -> int:
    total = 0
    for symbol in KLINE_STORE_SYMBOLS:
        try:
            points = kline.fetch_kline(symbol, limit=400)
        except Exception as exc:
            log.warning("kline %s failed: %s", symbol, exc)
            continue
        db.execute(delete(PricePoint).where(PricePoint.symbol == symbol))
        db.add_all(
            [
                PricePoint(
                    symbol=symbol,
                    trade_date=p["date"],
                    open=p["open"],
                    high=p["high"],
                    low=p["low"],
                    close=p["close"],
                )
                for p in points
            ]
        )
        db.commit()
        total += len(points)
    return total


def _collect_fuel(db: Session) -> int:
    items, _note = fuel.fetch_fuel()
    for item in items:
        row = db.query(FuelPrice).filter_by(province=item["province"]).one_or_none()
        if row is None:
            db.add(FuelPrice(**item))
        else:
            for key, value in item.items():
                setattr(row, key, value)
            row.updated_at = now()
    db.commit()
    return len(items)


def collect_one_rss(db: Session, source: RssSource) -> int:
    """采集单个 RSS 源，回写状态，返回新增条数。"""
    try:
        items = rss_collector.fetch_source(source)
    except Exception as exc:
        source.last_status = f"失败：{str(exc)[:200]}"
        source.last_fetched_at = now()
        source.last_count = 0
        db.commit()
        log.warning("rss source %s failed: %s", source.name, exc)
        raise

    guids = [i["guid"] for i in items]
    existing = set()
    if guids:
        existing = {
            row[0]
            for row in db.query(RssArticle.guid).filter(RssArticle.guid.in_(guids)).all()
        }
    new = [RssArticle(**i) for i in items if i["guid"] not in existing]
    db.add_all(new)

    source.last_status = "正常"
    source.last_fetched_at = now()
    source.last_count = len(new)
    db.commit()
    return len(new)


def _collect_rss(db: Session) -> int:
    sources = db.query(RssSource).filter(RssSource.enabled.is_(True)).all()
    total = 0
    for source in sources:
        try:
            total += collect_one_rss(db, source)
        except Exception:
            continue
    return total


def _collect_gold_cn(db: Session) -> int:
    data = gold_cn.fetch_gold_cn()
    total = 0
    for kind, rows in (("jewelry", data["jewelry"]), ("bank", data["banks"])):
        for item in rows:
            payload = {k: v for k, v in item.items() if k != "kind"}
            row = db.query(GoldPrice).filter_by(code=item["code"]).one_or_none()
            if row is None:
                db.add(GoldPrice(kind=kind, **payload))
            else:
                for key, value in payload.items():
                    setattr(row, key, value)
                row.kind = kind
                row.updated_at = now()
            total += 1
    db.commit()

    # 历史走势：四大行各自抓一份日线与 5 分钟分时，供前端按银行切换
    for code in gold_cn.BANKS:
        try:
            points = gold_cn.fetch_history(code, days=60)
            if points:
                db.execute(delete(GoldPoint).where(GoldPoint.code == code))
                db.add_all(
                    [
                        GoldPoint(
                            code=code,
                            trade_date=p["date"],
                            open=p["open"],
                            high=p["high"],
                            low=p["low"],
                            close=p["close"],
                        )
                        for p in points
                    ]
                )
                db.commit()
        except Exception as exc:
            db.rollback()
            log.warning("gold daily %s failed: %s", code, exc)

        try:
            bars = gold_cn.fetch_intraday(code, bars=400)
            if bars:
                db.execute(delete(GoldMinute).where(GoldMinute.code == code))
                db.add_all(
                    [
                        GoldMinute(
                            code=code,
                            bar_time=b["date"],
                            open=b["open"],
                            high=b["high"],
                            low=b["low"],
                            close=b["close"],
                        )
                        for b in bars
                    ]
                )
                db.commit()
        except Exception as exc:
            db.rollback()
            log.warning("gold intraday %s failed: %s", code, exc)

    return total


def backfill_deal_fingerprints() -> int:
    """给历史数据补指纹，让新采集的条目能和旧数据去重。"""
    db = SessionLocal()
    try:
        rows = db.query(Deal).filter(Deal.fingerprint == "").all()
        for row in rows:
            row.fingerprint = fingerprint(row.title, row.price)
        db.commit()
        return len(rows)
    except Exception as exc:
        db.rollback()
        log.warning("backfill deal fingerprints failed: %s", exc)
        return 0
    finally:
        db.close()


TASKS = {
    "flash": _collect_flash,
    "deals": _collect_deals,
    "quotes": _collect_quotes,
    "kline": _collect_kline,
    "fuel": _collect_fuel,
    "rss": _collect_rss,
    "gold_cn": _collect_gold_cn,
}


def run(task: str) -> dict:
    db = SessionLocal()
    try:
        count = TASKS[task](db)
        log.info("collected %s: %s rows", task, count)
        return {"task": task, "ok": True, "count": count}
    except Exception as exc:
        db.rollback()
        log.exception("collect %s failed", task)
        return {"task": task, "ok": False, "error": str(exc)}
    finally:
        db.close()


def run_all() -> list[dict]:
    return [run(name) for name in TASKS]
