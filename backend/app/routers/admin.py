from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..config import get_settings
from ..db import get_db
from ..models import (
    Deal,
    FuelPrice,
    NewsFlash,
    PageView,
    PricePoint,
    QuoteSnapshot,
    RssArticle,
    RssSource,
)
from ..schemas import HealthOut
from ..services import collector
from ..services.auth import require_admin
from ..utils.timeutil import now

router = APIRouter(prefix="/api/admin", tags=["admin"])
settings = get_settings()


@router.get("/health", response_model=HealthOut)
def health(db: Session = Depends(get_db)):
    counts = {
        "flash": db.query(func.count(NewsFlash.id)).scalar() or 0,
        "deals": db.query(func.count(Deal.id)).scalar() or 0,
        "quotes": db.query(func.count(QuoteSnapshot.id)).scalar() or 0,
        "kline": db.query(func.count(PricePoint.id)).scalar() or 0,
        "fuel": db.query(func.count(FuelPrice.id)).scalar() or 0,
        "rss_sources": db.query(func.count(RssSource.id)).scalar() or 0,
        "rss_articles": db.query(func.count(RssArticle.id)).scalar() or 0,
        "page_views": db.query(func.count(PageView.id)).scalar() or 0,
    }
    return HealthOut(
        status="ok",
        db="connected",
        counts=counts,
        timezone=settings.tz_name,
        server_time=now().strftime("%Y-%m-%d %H:%M:%S"),
    )


@router.post("/collect", dependencies=[Depends(require_admin)])
def collect(task: str | None = None):
    if task:
        if task not in collector.TASKS:
            raise HTTPException(400, f"未知任务：{task}")
        return collector.run(task)
    return collector.run_all()
