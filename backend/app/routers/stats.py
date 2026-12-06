"""管理端访问统计。所有时间按配置时区（默认中国）分桶。"""

from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import PageView
from ..services.auth import require_admin
from ..utils.timeutil import now

router = APIRouter(
    prefix="/api/admin/stats", tags=["stats"], dependencies=[Depends(require_admin)]
)


def _since(days: int) -> datetime:
    return now() - timedelta(days=days)


def _range_metrics(db: Session, start: datetime) -> dict:
    q = db.query(PageView).filter(PageView.created_at >= start)
    pv = q.count()
    uv = q.with_entities(func.count(func.distinct(PageView.visitor_id))).scalar() or 0
    sessions = q.with_entities(func.count(func.distinct(PageView.session_id))).scalar() or 0
    return {"pv": pv, "uv": uv, "sessions": sessions}


@router.get("/overview")
def overview(db: Session = Depends(get_db)):
    today_start = now().replace(hour=0, minute=0, second=0, microsecond=0)
    total_pv = db.query(func.count(PageView.id)).scalar() or 0
    total_uv = (
        db.query(func.count(func.distinct(PageView.visitor_id))).scalar() or 0
    )
    return {
        "today": _range_metrics(db, today_start),
        "last7": _range_metrics(db, _since(7)),
        "last30": _range_metrics(db, _since(30)),
        "total": {"pv": total_pv, "uv": total_uv},
    }


@router.get("/trend")
def trend(days: int = Query(14, ge=1, le=180), db: Session = Depends(get_db)):
    start = _since(days)
    day = func.date(PageView.created_at).label("d")
    rows = (
        db.query(
            day,
            func.count(PageView.id),
            func.count(func.distinct(PageView.visitor_id)),
        )
        .filter(PageView.created_at >= start)
        .group_by(day)
        .order_by(day)
        .all()
    )
    by_day = {str(r[0]): (r[1], r[2]) for r in rows}

    points = []
    for i in range(days - 1, -1, -1):
        d = (now() - timedelta(days=i)).strftime("%Y-%m-%d")
        pv, uv = by_day.get(d, (0, 0))
        points.append({"date": d, "pv": pv, "uv": uv})
    return {"points": points}


@router.get("/pages")
def top_pages(days: int = Query(7, ge=1, le=180), db: Session = Depends(get_db)):
    start = _since(days)
    rows = (
        db.query(PageView.path, PageView.title, func.count(PageView.id).label("c"))
        .filter(PageView.created_at >= start)
        .group_by(PageView.path, PageView.title)
        .order_by(func.count(PageView.id).desc())
        .limit(20)
        .all()
    )
    return [{"path": r[0], "title": r[1] or r[0], "views": r[2]} for r in rows]


@router.get("/sources")
def traffic_sources(days: int = Query(7, ge=1, le=180), db: Session = Depends(get_db)):
    """按来源域名聚合：完整 referrer 各不相同，必须先归一化再分组。"""
    start = _since(days)
    rows = (
        db.query(PageView.referrer, func.count(PageView.id))
        .filter(PageView.created_at >= start)
        .group_by(PageView.referrer)
        .all()
    )

    totals: dict[str, int] = {}
    for ref, count in rows:
        if not ref:
            label = "直接访问"
        else:
            try:
                from urllib.parse import urlparse

                label = urlparse(ref).netloc.replace("www.", "") or "直接访问"
            except Exception:
                label = ref[:60]
        totals[label] = totals.get(label, 0) + count

    ranked = sorted(totals.items(), key=lambda kv: kv[1], reverse=True)[:15]
    return [{"label": label, "views": views} for label, views in ranked]


@router.get("/devices")
def devices(days: int = Query(7, ge=1, le=180), db: Session = Depends(get_db)):
    start = _since(days)

    def group(col):
        rows = (
            db.query(col, func.count(PageView.id))
            .filter(PageView.created_at >= start)
            .group_by(col)
            .order_by(func.count(PageView.id).desc())
            .all()
        )
        return [{"name": r[0] or "未知", "views": r[1]} for r in rows]

    return {
        "device": group(PageView.device),
        "browser": group(PageView.browser),
        "os": group(PageView.os),
    }


@router.get("/regions")
def regions(days: int = Query(7, ge=1, le=180), db: Session = Depends(get_db)):
    start = _since(days)
    rows = (
        db.query(PageView.province, func.count(PageView.id))
        .filter(PageView.created_at >= start, PageView.province != "")
        .group_by(PageView.province)
        .order_by(func.count(PageView.id).desc())
        .limit(15)
        .all()
    )
    return [{"province": r[0], "views": r[1]} for r in rows]


@router.get("/realtime")
def realtime(minutes: int = Query(5, ge=1, le=60), db: Session = Depends(get_db)):
    start = now() - timedelta(minutes=minutes)
    rows = (
        db.query(
            func.date_format(PageView.created_at, "%H:%i").label("m"),
            func.count(PageView.id),
        )
        .filter(PageView.created_at >= start)
        .group_by("m")
        .order_by("m")
        .all()
    )
    online = (
        db.query(func.count(func.distinct(PageView.visitor_id)))
        .filter(PageView.created_at >= start)
        .scalar()
        or 0
    )
    return {
        "minutes": minutes,
        "online": online,
        "points": [{"time": r[0], "pv": r[1]} for r in rows],
    }


@router.get("/recent")
def recent(limit: int = Query(20, ge=1, le=100), db: Session = Depends(get_db)):
    rows = (
        db.query(PageView).order_by(PageView.created_at.desc()).limit(limit).all()
    )
    return [
        {
            "path": r.path,
            "title": r.title,
            "province": r.province,
            "device": r.device,
            "browser": r.browser,
            "referrer": r.referrer,
            "created_at": r.created_at.strftime("%Y-%m-%d %H:%M:%S"),
        }
        for r in rows
    ]
