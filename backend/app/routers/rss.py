from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import RssArticle, RssSource
from ..schemas import (
    Page,
    RssArticleOut,
    RssSourceCreate,
    RssSourceOut,
    RssSourceUpdate,
)
from ..services import collector
from ..services.auth import require_admin

router = APIRouter(prefix="/api/rss", tags=["rss"])


# ---------- 前台读取 ----------
@router.get("/articles", response_model=Page)
def list_articles(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    category: str | None = None,
    source_id: int | None = None,
    keyword: str | None = None,
    db: Session = Depends(get_db),
):
    q = db.query(RssArticle)
    if category:
        q = q.filter(RssArticle.category == category)
    if source_id:
        q = q.filter(RssArticle.source_id == source_id)
    if keyword:
        q = q.filter(RssArticle.title.like(f"%{keyword}%"))
    total = q.with_entities(func.count(RssArticle.id)).scalar() or 0
    rows = (
        q.order_by(RssArticle.published_at.desc())
        .offset((page - 1) * size)
        .limit(size)
        .all()
    )
    return Page(total=total, items=[RssArticleOut.model_validate(r) for r in rows])


@router.get("/categories")
def categories(db: Session = Depends(get_db)):
    rows = (
        db.query(RssArticle.category, func.count(RssArticle.id))
        .filter(RssArticle.category != "")
        .group_by(RssArticle.category)
        .order_by(func.count(RssArticle.id).desc())
        .all()
    )
    return [{"name": r[0], "count": r[1]} for r in rows]


# ---------- 管理端 ----------
admin = APIRouter(
    prefix="/api/admin/rss", tags=["rss-admin"], dependencies=[Depends(require_admin)]
)


@admin.get("/sources", response_model=list[RssSourceOut])
def list_sources(db: Session = Depends(get_db)):
    return [RssSourceOut.model_validate(r) for r in db.query(RssSource).order_by(RssSource.id).all()]


@admin.post("/sources", response_model=RssSourceOut)
def create_source(payload: RssSourceCreate, db: Session = Depends(get_db)):
    url = payload.url.strip()
    if not url.startswith(("http://", "https://")):
        raise HTTPException(400, "RSS 地址必须以 http:// 或 https:// 开头")
    if db.query(RssSource).filter(RssSource.url == url).first():
        raise HTTPException(409, "这个 RSS 地址已经添加过了")
    row = RssSource(**{**payload.model_dump(), "url": url})
    db.add(row)
    db.commit()
    db.refresh(row)
    return RssSourceOut.model_validate(row)


@admin.patch("/sources/{source_id}", response_model=RssSourceOut)
def update_source(source_id: int, payload: RssSourceUpdate, db: Session = Depends(get_db)):
    row = db.get(RssSource, source_id)
    if not row:
        raise HTTPException(404, "RSS 源不存在")
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(row, key, value)
    db.commit()
    db.refresh(row)
    return RssSourceOut.model_validate(row)


@admin.delete("/sources/{source_id}")
def delete_source(source_id: int, db: Session = Depends(get_db)):
    row = db.get(RssSource, source_id)
    if not row:
        raise HTTPException(404, "RSS 源不存在")
    db.delete(row)
    db.commit()
    return {"ok": True}


@admin.post("/sources/{source_id}/fetch")
def fetch_source(source_id: int, db: Session = Depends(get_db)):
    row = db.get(RssSource, source_id)
    if not row:
        raise HTTPException(404, "RSS 源不存在")
    try:
        added = collector.collect_one_rss(db, row)
        return {"ok": True, "added": added, "status": row.last_status}
    except Exception as exc:
        raise HTTPException(502, f"抓取失败：{exc}") from exc


@admin.post("/fetch-all")
def fetch_all(db: Session = Depends(get_db)):
    return collector.run("rss")


@admin.get("/articles", response_model=Page)
def admin_articles(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    source_id: int | None = None,
    db: Session = Depends(get_db),
):
    q = db.query(RssArticle)
    if source_id:
        q = q.filter(RssArticle.source_id == source_id)
    total = q.with_entities(func.count(RssArticle.id)).scalar() or 0
    rows = (
        q.order_by(RssArticle.published_at.desc())
        .offset((page - 1) * size)
        .limit(size)
        .all()
    )
    return Page(total=total, items=[RssArticleOut.model_validate(r) for r in rows])


@admin.delete("/articles/{article_id}")
def delete_article(article_id: int, db: Session = Depends(get_db)):
    row = db.get(RssArticle, article_id)
    if not row:
        raise HTTPException(404, "文章不存在")
    db.delete(row)
    db.commit()
    return {"ok": True}
