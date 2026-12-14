"""推广订单：增量同步、列表与佣金报表。"""

from collections import defaultdict
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import DealOrder
from ..schemas import DealOrderOut, Page
from ..services.auth import require_admin
from ..services.orders import get_last_sync, order_start, sync_pdd_orders

router = APIRouter(
    prefix="/api/admin", tags=["admin-orders"], dependencies=[Depends(require_admin)]
)


def _time_expr():
    return func.coalesce(DealOrder.pay_time, DealOrder.order_time, DealOrder.update_time)


def _round(value) -> float:
    return round(float(value or 0), 2)


@router.post("/deal-orders/sync")
def sync_orders(
    days: int | None = Query(None, ge=1, le=89),
    db: Session = Depends(get_db),
):
    try:
        result = sync_pdd_orders(db, days_back=days)
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    except Exception as exc:
        raise HTTPException(502, f"同步失败：{exc}")
    return {"ok": True, **result, "last_sync": get_last_sync(db)}


@router.get("/deal-orders", response_model=Page)
def list_orders(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    platform: str | None = None,
    status: int | None = None,
    keyword: str | None = None,
    days: int | None = Query(None, ge=1, le=365),
    db: Session = Depends(get_db),
):
    q = db.query(DealOrder)
    if platform:
        q = q.filter(DealOrder.platform == platform)
    if status is not None:
        q = q.filter(DealOrder.status == status)
    if keyword:
        q = q.filter(
            or_(
                DealOrder.order_id.like(f"%{keyword}%"),
                DealOrder.goods_name.like(f"%{keyword}%"),
            )
        )
    if days:
        q = q.filter(_time_expr() >= order_start(days))
    total = q.with_entities(func.count(DealOrder.id)).scalar() or 0
    rows = (
        q.order_by(_time_expr().desc())
        .offset((page - 1) * size)
        .limit(size)
        .all()
    )
    return Page(total=total, items=[DealOrderOut.model_validate(r) for r in rows])


@router.get("/deal-orders/stats")
def order_stats(
    days: int = Query(30, ge=1, le=365),
    db: Session = Depends(get_db),
):
    start = order_start(days)
    rows = db.query(DealOrder).filter(_time_expr() >= start).all()

    totals = {"orders": len(rows), "amount": 0.0, "commission": 0.0, "settled": 0.0}
    platforms = defaultdict(lambda: {"orders": 0, "amount": 0.0, "commission": 0.0})
    statuses = defaultdict(lambda: {"orders": 0, "commission": 0.0})
    bucket = defaultdict(lambda: {"orders": 0, "amount": 0.0, "commission": 0.0})

    for row in rows:
        amount = float(row.amount or 0)
        commission = float(row.commission or 0)
        totals["amount"] += amount
        totals["commission"] += commission
        if row.status == 4 or "结算" in (row.status_text or ""):
            totals["settled"] += commission

        p = platforms[row.platform or "未知"]
        p["orders"] += 1
        p["amount"] += amount
        p["commission"] += commission

        s = statuses[row.status_text or str(row.status)]
        s["orders"] += 1
        s["commission"] += commission

        stamp = row.pay_time or row.order_time or row.update_time
        if stamp:
            b = bucket[stamp.strftime("%Y-%m-%d")]
            b["orders"] += 1
            b["amount"] += amount
            b["commission"] += commission

    start_date = start.date()
    trend = []
    for i in range(days):
        day = (start_date + timedelta(days=i)).isoformat()
        item = bucket.get(day, {"orders": 0, "amount": 0.0, "commission": 0.0})
        trend.append(
            {
                "date": day,
                "orders": item["orders"],
                "amount": _round(item["amount"]),
                "commission": _round(item["commission"]),
            }
        )

    return {
        "days": days,
        "last_sync": get_last_sync(db),
        "totals": {
            "orders": totals["orders"],
            "amount": _round(totals["amount"]),
            "commission": _round(totals["commission"]),
            "settled": _round(totals["settled"]),
        },
        "by_platform": [
            {
                "platform": name,
                "orders": data["orders"],
                "amount": _round(data["amount"]),
                "commission": _round(data["commission"]),
            }
            for name, data in sorted(
                platforms.items(), key=lambda kv: kv[1]["commission"], reverse=True
            )
        ],
        "status": [
            {
                "text": name,
                "orders": data["orders"],
                "commission": _round(data["commission"]),
            }
            for name, data in sorted(
                statuses.items(), key=lambda kv: kv[1]["orders"], reverse=True
            )
        ],
        "trend": trend,
    }
