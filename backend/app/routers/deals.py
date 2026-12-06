from fastapi import APIRouter, Depends, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import Deal
from ..schemas import DealOut, Page

router = APIRouter(prefix="/api/deals", tags=["deals"])


@router.get("", response_model=Page)
def list_deals(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    keyword: str | None = None,
    category: str | None = None,
    mall: str | None = None,
    db: Session = Depends(get_db),
):
    q = db.query(Deal)
    if keyword:
        q = q.filter(Deal.title.like(f"%{keyword}%"))
    if category:
        q = q.filter(Deal.category == category)
    if mall:
        q = q.filter(Deal.mall == mall)
    total = q.with_entities(func.count(Deal.id)).scalar() or 0
    rows = (
        q.order_by(Deal.published_at.desc())
        .offset((page - 1) * size)
        .limit(size)
        .all()
    )
    return Page(total=total, items=[DealOut.model_validate(r) for r in rows])


@router.get("/facets")
def deal_facets(db: Session = Depends(get_db)):
    cats = (
        db.query(Deal.category, func.count(Deal.id))
        .filter(Deal.category != "")
        .group_by(Deal.category)
        .order_by(func.count(Deal.id).desc())
        .limit(20)
        .all()
    )
    malls = (
        db.query(Deal.mall, func.count(Deal.id))
        .filter(Deal.mall != "")
        .group_by(Deal.mall)
        .order_by(func.count(Deal.id).desc())
        .limit(20)
        .all()
    )
    return {
        "categories": [{"name": c, "count": n} for c, n in cats],
        "malls": [{"name": m, "count": n} for m, n in malls],
    }
