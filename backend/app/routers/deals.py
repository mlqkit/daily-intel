from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import Deal, DealClick, DealTag, deal_tag_link
from ..schemas import DealOut, Page
from ..services.geo import location_for_ip
from ..services.tracking import parse_ua
from ..utils.request import client_ip
from ..utils.timeutil import now

router = APIRouter(prefix="/api/deals", tags=["deals"])


def _visible_conditions():
    """用户端只展示有效且未过截止时间的条目。"""
    current = now()
    return (
        Deal.status == "active",
        or_(Deal.end_at.is_(None), Deal.end_at >= current),
        or_(Deal.coupon_end.is_(None), Deal.coupon_end >= current),
    )


@router.get("", response_model=Page)
def list_deals(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    keyword: str | None = None,
    kind: str | None = None,
    source: str | None = None,
    category: str | None = None,
    mall: str | None = None,
    tag: str | None = None,
    db: Session = Depends(get_db),
):
    q = db.query(Deal).filter(*_visible_conditions())
    if keyword:
        q = q.filter(Deal.title.like(f"%{keyword}%"))
    if kind:
        q = q.filter(Deal.kind == kind)
    if source:
        q = q.filter(Deal.source == source)
    if category:
        q = q.filter(Deal.category == category)
    if mall:
        q = q.filter(Deal.mall == mall)
    if tag:
        q = q.filter(Deal.tags.any(DealTag.name == tag))
    total = q.with_entities(func.count(Deal.id)).scalar() or 0
    rows = (
        q.order_by(Deal.published_at.desc())
        .offset((page - 1) * size)
        .limit(size)
        .all()
    )
    return Page(total=total, items=[DealOut.model_validate(r) for r in rows])


@router.get("/facets")
def deal_facets(kind: str | None = None, db: Session = Depends(get_db)):
    conds = _visible_conditions()
    if kind:
        conds = (*conds, Deal.kind == kind)

    kinds = (
        db.query(Deal.kind, func.count(Deal.id))
        .filter(Deal.kind != "", *_visible_conditions())
        .group_by(Deal.kind)
        .all()
    )
    sources = (
        db.query(Deal.source, func.count(Deal.id))
        .filter(Deal.source != "", *conds)
        .group_by(Deal.source)
        .order_by(func.count(Deal.id).desc())
        .all()
    )
    cats = (
        db.query(Deal.category, func.count(Deal.id))
        .filter(Deal.category != "", *conds)
        .group_by(Deal.category)
        .order_by(func.count(Deal.id).desc())
        .limit(30)
        .all()
    )
    malls = (
        db.query(Deal.mall, func.count(Deal.id))
        .filter(Deal.mall != "", *conds)
        .group_by(Deal.mall)
        .order_by(func.count(Deal.id).desc())
        .limit(20)
        .all()
    )
    tags = (
        db.query(DealTag.name, func.count(deal_tag_link.c.deal_id))
        .join(deal_tag_link, deal_tag_link.c.tag_id == DealTag.id)
        .join(Deal, Deal.id == deal_tag_link.c.deal_id)
        .filter(*conds)
        .group_by(DealTag.name)
        .order_by(func.count(deal_tag_link.c.deal_id).desc())
        .limit(30)
        .all()
    )
    return {
        "kinds": [{"name": k, "count": n} for k, n in kinds],
        "sources": [{"name": s, "count": n} for s, n in sources],
        "categories": [{"name": c, "count": n} for c, n in cats],
        "malls": [{"name": m, "count": n} for m, n in malls],
        "tags": [{"name": t, "count": n} for t, n in tags],
    }


@router.post("/{deal_id}/click")
def record_click(deal_id: int, request: Request, db: Session = Depends(get_db)):
    """记录一次福利点击，按平台汇总当日点击量与去重人数。"""
    deal = db.get(Deal, deal_id)
    if deal is None:
        raise HTTPException(404, "条目不存在")
    ip = client_ip(request)
    visitor = (request.headers.get("x-visitor-id") or "").strip() or f"ip-{ip}"
    device, browser, os_name = parse_ua(request.headers.get("user-agent", ""))
    province, city = location_for_ip(ip)
    db.add(
        DealClick(
            deal_id=deal.id,
            platform=(deal.mall or "")[:64],
            source=(deal.source or "")[:32],
            kind=(deal.kind or "")[:16],
            device=device,
            browser=browser,
            os=os_name,
            visitor_id=visitor[:64],
            ip=ip[:64],
            province=province[:32],
            city=city[:32],
            referrer=(request.headers.get("referer") or "")[:512],
            click_date=now().strftime("%Y-%m-%d"),
        )
    )
    db.commit()
    return {"ok": True}
