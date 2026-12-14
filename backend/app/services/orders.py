"""推广订单同步：多多进宝增量订单 → deal_order 表。

PDD 订单接口按「更新时间」增量查询，单次窗口不超过 24 小时，
且要求倒序翻页以避免漏单。这里按窗口切片、倒序拉取后按订单号 upsert。
"""

import logging
import math
import threading
from datetime import datetime, time, timedelta

from sqlalchemy.orm import Session

from ..models import AppSetting, DealOrder
from ..utils.timeutil import TZ, from_timestamp, now
from .collectors.deals.pdd import call_api
from .deal_config import load_deal_config

log = logging.getLogger("orders")

ORDER_API = "pdd.ddk.order.list.increment.get"
WATERMARK_KEY = "pdd_order_sync_at"
PAGE_SIZE = 50
MAX_BACKFILL_DAYS = 89

PDD_STATUS = {
    0: "未支付",
    1: "已支付",
    2: "已收货",
    3: "审核成功",
    4: "已结算",
    5: "已取消",
}

_sync_lock = threading.Lock()


def _as_list(value) -> list:
    if isinstance(value, list):
        return value
    if isinstance(value, dict):
        for inner in value.values():
            if isinstance(inner, list):
                return inner
    return []


def _epoch(value: datetime) -> int:
    return int(value.replace(tzinfo=TZ).timestamp())


def _to_dt(value) -> datetime | None:
    try:
        return from_timestamp(int(value))
    except (TypeError, ValueError):
        return None


def _to_yuan(cents) -> float:
    try:
        return round(int(cents) / 100, 2)
    except (TypeError, ValueError):
        return 0.0


def _error_text(payload: dict) -> str:
    error = payload.get("error_response") or {}
    code = error.get("error_code") or error.get("sub_code") or ""
    detail = error.get("error_msg") or error.get("sub_msg") or "未知错误"
    return f"{code}：{detail}" if code else str(detail)


def _chunks(start: datetime, end: datetime):
    cursor = start
    while cursor < end:
        nxt = min(cursor + timedelta(hours=24), end)
        yield cursor, nxt
        cursor = nxt


def _fetch_window(cfg: dict, start: datetime, end: datetime) -> list[dict]:
    """拉取一个 ≤24h 窗口内的订单，倒序翻页。"""
    params = {
        "type": ORDER_API,
        "start_update_time": str(_epoch(start)),
        "end_update_time": str(_epoch(end)),
        "query_order_type": "1",
        "page_size": str(PAGE_SIZE),
    }
    first = call_api(cfg, {**params, "page": "1"})
    if isinstance(first.get("error_response"), dict):
        raise RuntimeError("多多进宝订单接口错误 " + _error_text(first))

    body = first.get("order_list_get_response") or {}
    total = int(body.get("total_count") or 0)
    orders = _as_list(body.get("order_list"))
    pages = min(10000, math.ceil(total / PAGE_SIZE))

    # 增量同步要求从最后一页往回取，避免翻页过程中数据变化导致漏单
    for page in range(pages, 1, -1):
        payload = call_api(cfg, {**params, "page": str(page)})
        if isinstance(payload.get("error_response"), dict):
            raise RuntimeError("多多进宝订单接口错误 " + _error_text(payload))
        chunk = _as_list(
            (payload.get("order_list_get_response") or {}).get("order_list")
        )
        orders.extend(chunk)
    return orders


def _to_row(order: dict) -> dict | None:
    order_id = str(order.get("order_id") or order.get("order_sn") or "").strip()
    if not order_id:
        return None
    try:
        status = int(order.get("order_status") or 0)
    except (TypeError, ValueError):
        status = 0
    return {
        "order_id": order_id,
        "pid": str(order.get("p_id") or order.get("pid") or "")[:64],
        "goods_id": str(order.get("goods_id") or "")[:64],
        "goods_name": (order.get("goods_name") or "")[:512],
        "goods_thumb": (
            order.get("goods_thumbnail_url") or order.get("goods_image_url") or ""
        )[:512],
        "amount": _to_yuan(order.get("order_amount")),
        "commission": _to_yuan(order.get("promotion_amount")),
        "status": status,
        "status_text": (
            order.get("order_status_desc") or PDD_STATUS.get(status, "")
        )[:32],
        "order_time": _to_dt(order.get("order_create_time")),
        "pay_time": _to_dt(order.get("order_pay_time")),
        "settle_time": _to_dt(order.get("order_settle_time")),
        "update_time": _to_dt(order.get("order_modify_at")) or now(),
    }


def _upsert(db: Session, rows: list[dict]) -> tuple[int, int]:
    ids = [row["order_id"] for row in rows]
    existing: dict[str, DealOrder] = {}
    for i in range(0, len(ids), 500):
        chunk = ids[i : i + 500]
        found = (
            db.query(DealOrder)
            .filter(DealOrder.platform == "pdd", DealOrder.order_id.in_(chunk))
            .all()
        )
        existing.update({row.order_id: row for row in found})

    created = updated = 0
    for data in rows:
        row = existing.get(data["order_id"])
        if row is None:
            db.add(DealOrder(platform="pdd", synced_at=now(), **data))
            created += 1
        else:
            for key, value in data.items():
                setattr(row, key, value)
            row.synced_at = now()
            updated += 1
    db.commit()
    return created, updated


def get_last_sync(db: Session) -> str:
    row = db.get(AppSetting, WATERMARK_KEY)
    return row.value if row and row.value else ""


def _set_last_sync(db: Session, value: str) -> None:
    row = db.get(AppSetting, WATERMARK_KEY)
    if row is None:
        db.add(AppSetting(key=WATERMARK_KEY, value=value))
    else:
        row.value = value
    db.commit()


def sync_pdd_orders(db: Session, days_back: int | None = None) -> dict:
    """同步多多进宝订单；同一进程内串行，避免手动与定时任务并发重复写。"""
    if not _sync_lock.acquire(blocking=False):
        raise RuntimeError("订单同步正在进行，请稍后再试")
    try:
        return _sync_pdd_orders(db, days_back)
    finally:
        _sync_lock.release()


def _sync_pdd_orders(db: Session, days_back: int | None = None) -> dict:
    """days_back 为空时从上次水位继续；首次同步回溯 7 天。"""
    cfg = load_deal_config(db)
    if not (cfg.get("pdd_client_id") and cfg.get("pdd_client_secret")):
        raise ValueError("多多进宝凭证不完整，请先配置 Client ID / Client Secret")

    end = now()
    floor = end - timedelta(days=MAX_BACKFILL_DAYS)
    if days_back:
        start = end - timedelta(days=max(1, min(days_back, MAX_BACKFILL_DAYS)))
    else:
        last = get_last_sync(db)
        if last:
            try:
                start = datetime.fromisoformat(last) - timedelta(hours=1)
            except ValueError:
                start = end - timedelta(days=7)
        else:
            start = end - timedelta(days=7)
    start = max(start, floor)
    if start >= end:
        start = end - timedelta(hours=1)

    collected: dict[str, dict] = {}
    for chunk_start, chunk_end in _chunks(start, end):
        for raw in _fetch_window(cfg, chunk_start, chunk_end):
            row = _to_row(raw)
            if row is not None:
                collected[row["order_id"]] = row
        log.info("pdd orders synced window %s ~ %s", chunk_start, chunk_end)

    rows = list(collected.values())
    created, updated = _upsert(db, rows)
    _set_last_sync(db, now().isoformat(timespec="seconds"))
    return {
        "new": created,
        "updated": updated,
        "total": len(rows),
        "since": start.isoformat(timespec="seconds"),
        "until": end.isoformat(timespec="seconds"),
    }


def order_start(days: int) -> datetime:
    """报表统计的起始时间：含今天在内的 N 个自然日。"""
    return datetime.combine(now().date() - timedelta(days=days - 1), time.min)
