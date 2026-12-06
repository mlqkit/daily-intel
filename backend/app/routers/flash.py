from fastapi import APIRouter, Depends, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import NewsFlash
from ..schemas import FlashOut, Page

router = APIRouter(prefix="/api/flash", tags=["flash"])


@router.get("", response_model=Page)
def list_flash(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    keyword: str | None = None,
    db: Session = Depends(get_db),
):
    q = db.query(NewsFlash)
    if keyword:
        q = q.filter(NewsFlash.content.like(f"%{keyword}%"))
    total = q.with_entities(func.count(NewsFlash.id)).scalar() or 0
    rows = (
        q.order_by(NewsFlash.published_at.desc())
        .offset((page - 1) * size)
        .limit(size)
        .all()
    )
    return Page(total=total, items=[FlashOut.model_validate(r) for r in rows])
