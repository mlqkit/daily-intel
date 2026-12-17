"""福利管理：手工录入白嫖/优惠、分类标签维护、按源采集。"""

import uuid
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import Deal, DealCategory, DealClick, DealTag
from ..schemas import (
    DealBulkDelete,
    DealCategoryIn,
    DealCategoryOut,
    DealConfigIn,
    DealCreate,
    DealOut,
    DealTagIn,
    DealTagOut,
    DealTestIn,
    DealUpdate,
    Page,
)
from ..services import collector
from ..services.auth import require_admin
from ..services.deal_config import load_deal_config, masked_deal_config, save_deal_config
from ..services.dedupe import fingerprint
from ..utils.timeutil import now

router = APIRouter(prefix="/api/admin", tags=["admin-deals"], dependencies=[Depends(require_admin)])


def _resolve_tags(db: Session, names: list[str]) -> list[DealTag]:
    result: list[DealTag] = []
    for raw in names:
        name = (raw or "").strip()
        if not name:
            continue
        tag = db.query(DealTag).filter(DealTag.name == name).one_or_none()
        if tag is None:
            tag = DealTag(name=name[:32])
            db.add(tag)
            db.flush()
        result.append(tag)
    return result


def _sync_category(deal: Deal, category_id: int | None, db: Session) -> None:
    if category_id is None:
        deal.category_id = None
        deal.category = ""
        return
    cat = db.get(DealCategory, category_id)
    if cat is None:
        raise HTTPException(400, "分类不存在")
    deal.category_id = cat.id
    deal.category = cat.name


@router.get("/deals", response_model=Page)
def list_deals(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    keyword: str | None = None,
    kind: str | None = None,
    source: str | None = None,
    status: str | None = None,
    category_id: int | None = None,
    db: Session = Depends(get_db),
):
    q = db.query(Deal)
    if keyword:
        q = q.filter(or_(Deal.title.like(f"%{keyword}%"), Deal.shop_name.like(f"%{keyword}%")))
    if kind:
        q = q.filter(Deal.kind == kind)
    if source:
        q = q.filter(Deal.source == source)
    if status:
        q = q.filter(Deal.status == status)
    if category_id:
        q = q.filter(Deal.category_id == category_id)
    total = q.with_entities(func.count(Deal.id)).scalar() or 0
    rows = (
        q.order_by(Deal.published_at.desc())
        .offset((page - 1) * size)
        .limit(size)
        .all()
    )
    return Page(total=total, items=[DealOut.model_validate(r) for r in rows])


@router.post("/deals/collect")
def collect_deals(source: str | None = None, db: Session = Depends(get_db)):
    try:
        result = (
            collector.collect_deals_source(db, source)
            if source
            else collector.collect_deals_all(db)
        )
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    errors = result["errors"]
    return {"ok": not errors, "count": result["count"], "errors": errors}


@router.post("/deals/test")
def test_deals(
    source: str = Query("taobao"),
    payload: DealTestIn | None = None,
    db: Session = Depends(get_db),
):
    """试拉指定福利源：只验证凭证与接口，不入库。"""
    overrides = payload.model_dump(exclude_none=True) if payload else {}
    try:
        return collector.test_deals_source(db, source, overrides)
    except ValueError as exc:
        raise HTTPException(400, str(exc))


@router.post("/deals/taobao/materials")
def taobao_materials(
    payload: DealTestIn | None = None,
    refresh: bool = Query(False),
    db: Session = Depends(get_db),
):
    """查询淘宝联盟官方物料库列表，供后台物料下拉使用。"""
    from ..services.collectors.deals.taobao import list_material_ids

    cfg = load_deal_config(db)
    for key, value in (payload.model_dump(exclude_none=True) if payload else {}).items():
        if value:
            cfg[key] = value
    app_key = (cfg.get("taobao_app_key") or "").strip()
    app_secret = (cfg.get("taobao_app_secret") or "").strip()
    if not app_key or not app_secret:
        raise HTTPException(400, "请先填写淘宝联盟 App Key 和 App Secret")
    try:
        items = list_material_ids(app_key, app_secret, refresh=refresh)
    except RuntimeError as exc:
        raise HTTPException(400, str(exc))
    return {"items": items, "total": len(items)}


@router.post("/deals", response_model=DealOut)
def create_deal(payload: DealCreate, db: Session = Depends(get_db)):
    deal = Deal(
        external_id=f"manual-{uuid.uuid4().hex[:16]}",
        source="manual",
        is_manual=True,
        published_at=payload.published_at or now(),
    )
    data = payload.model_dump(exclude={"tags", "category_id", "published_at"})
    for key, value in data.items():
        setattr(deal, key, value)
    _sync_category(deal, payload.category_id, db)
    deal.tags = _resolve_tags(db, payload.tags)
    deal.fingerprint = fingerprint(deal.title, deal.price)
    db.add(deal)
    db.commit()
    db.refresh(deal)
    return DealOut.model_validate(deal)


@router.patch("/deals/{deal_id}", response_model=DealOut)
def update_deal(deal_id: int, payload: DealUpdate, db: Session = Depends(get_db)):
    deal = db.get(Deal, deal_id)
    if deal is None:
        raise HTTPException(404, "条目不存在")
    data = payload.model_dump(exclude_unset=True)
    tags = data.pop("tags", None)
    if "category_id" in data:
        _sync_category(deal, data.pop("category_id"), db)
    for key, value in data.items():
        setattr(deal, key, value)
    if tags is not None:
        deal.tags = _resolve_tags(db, tags)
    if "title" in data or "price" in data:
        deal.fingerprint = fingerprint(deal.title, deal.price)
    db.commit()
    db.refresh(deal)
    return DealOut.model_validate(deal)


@router.delete("/deals/{deal_id}")
def delete_deal(deal_id: int, db: Session = Depends(get_db)):
    deal = db.get(Deal, deal_id)
    if deal is None:
        raise HTTPException(404, "条目不存在")
    db.delete(deal)
    db.commit()
    return {"ok": True}


@router.post("/deals/bulk-delete")
def bulk_delete_deals(payload: DealBulkDelete, db: Session = Depends(get_db)):
    ids = list(dict.fromkeys(payload.ids))
    deals = db.query(Deal).filter(Deal.id.in_(ids)).all()
    if not deals:
        raise HTTPException(404, "条目不存在")
    for deal in deals:
        db.delete(deal)
    db.commit()
    return {"ok": True, "deleted": len(deals)}


# ---------------- 分类 ----------------

@router.get("/deal-categories", response_model=list[DealCategoryOut])
def list_categories(db: Session = Depends(get_db)):
    rows = db.query(DealCategory).order_by(DealCategory.sort, DealCategory.id).all()
    return [DealCategoryOut.model_validate(r) for r in rows]


@router.post("/deal-categories", response_model=DealCategoryOut)
def create_category(payload: DealCategoryIn, db: Session = Depends(get_db)):
    if db.query(DealCategory).filter(DealCategory.name == payload.name).first():
        raise HTTPException(400, "分类已存在")
    cat = DealCategory(**payload.model_dump())
    db.add(cat)
    db.commit()
    db.refresh(cat)
    return DealCategoryOut.model_validate(cat)


@router.patch("/deal-categories/{cat_id}", response_model=DealCategoryOut)
def update_category(cat_id: int, payload: DealCategoryIn, db: Session = Depends(get_db)):
    cat = db.get(DealCategory, cat_id)
    if cat is None:
        raise HTTPException(404, "分类不存在")
    for key, value in payload.model_dump().items():
        setattr(cat, key, value)
    db.commit()
    db.refresh(cat)
    return DealCategoryOut.model_validate(cat)


@router.delete("/deal-categories/{cat_id}")
def delete_category(cat_id: int, db: Session = Depends(get_db)):
    cat = db.get(DealCategory, cat_id)
    if cat is None:
        raise HTTPException(404, "分类不存在")
    db.delete(cat)
    db.commit()
    return {"ok": True}


# ---------------- 标签 ----------------

@router.get("/deal-tags", response_model=list[DealTagOut])
def list_tags(db: Session = Depends(get_db)):
    rows = db.query(DealTag).order_by(DealTag.name).all()
    return [DealTagOut.model_validate(r) for r in rows]


@router.post("/deal-tags", response_model=DealTagOut)
def create_tag(payload: DealTagIn, db: Session = Depends(get_db)):
    if db.query(DealTag).filter(DealTag.name == payload.name).first():
        raise HTTPException(400, "标签已存在")
    tag = DealTag(**payload.model_dump())
    db.add(tag)
    db.commit()
    db.refresh(tag)
    return DealTagOut.model_validate(tag)


@router.delete("/deal-tags/{tag_id}")
def delete_tag(tag_id: int, db: Session = Depends(get_db)):
    tag = db.get(DealTag, tag_id)
    if tag is None:
        raise HTTPException(404, "标签不存在")
    db.delete(tag)
    db.commit()
    return {"ok": True}


# ---------------- 源凭证配置 ----------------

@router.get("/deal-config")
def get_deal_config(db: Session = Depends(get_db)):
    return masked_deal_config(load_deal_config(db))


@router.put("/deal-config")
def update_deal_config(payload: DealConfigIn, db: Session = Depends(get_db)):
    save_deal_config(db, payload.model_dump())
    collector.apply_deals_interval(payload.deals_interval_minutes)
    return masked_deal_config(load_deal_config(db))


# ---------------- 点击统计 ----------------

@router.get("/deal-clicks/stats")
def click_stats(days: int = Query(14, ge=1, le=365), db: Session = Depends(get_db)):
    start = (now().date() - timedelta(days=days - 1)).isoformat()
    today = now().strftime("%Y-%m-%d")

    rows = (
        db.query(
            DealClick.click_date,
            DealClick.platform,
            func.count(DealClick.id),
            func.count(func.distinct(DealClick.visitor_id)),
        )
        .filter(DealClick.click_date >= start)
        .group_by(DealClick.click_date, DealClick.platform)
        .order_by(DealClick.click_date.desc(), func.count(DealClick.id).desc())
        .all()
    )
    by_platform = (
        db.query(
            DealClick.platform,
            func.count(DealClick.id),
            func.count(func.distinct(DealClick.visitor_id)),
        )
        .filter(DealClick.click_date >= start)
        .group_by(DealClick.platform)
        .order_by(func.count(DealClick.id).desc())
        .all()
    )
    today_rows = (
        db.query(
            DealClick.platform,
            func.count(DealClick.id),
            func.count(func.distinct(DealClick.visitor_id)),
        )
        .filter(DealClick.click_date == today)
        .group_by(DealClick.platform)
        .all()
    )
    trend = (
        db.query(
            DealClick.click_date,
            func.count(DealClick.id),
            func.count(func.distinct(DealClick.visitor_id)),
        )
        .filter(DealClick.click_date >= start)
        .group_by(DealClick.click_date)
        .order_by(DealClick.click_date)
        .all()
    )
    devices = (
        db.query(
            DealClick.device,
            func.count(DealClick.id),
            func.count(func.distinct(DealClick.visitor_id)),
        )
        .filter(DealClick.click_date >= start)
        .group_by(DealClick.device)
        .order_by(func.count(DealClick.id).desc())
        .all()
    )
    top_ips = (
        db.query(
            DealClick.ip,
            func.count(DealClick.id),
            func.count(func.distinct(DealClick.visitor_id)),
        )
        .filter(DealClick.click_date >= start, DealClick.ip != "")
        .group_by(DealClick.ip)
        .order_by(func.count(DealClick.id).desc())
        .limit(20)
        .all()
    )
    provinces = (
        db.query(
            DealClick.province,
            func.count(DealClick.id),
            func.count(func.distinct(DealClick.visitor_id)),
        )
        .filter(DealClick.click_date >= start, DealClick.province != "")
        .group_by(DealClick.province)
        .order_by(func.count(DealClick.id).desc())
        .limit(20)
        .all()
    )
    cities = (
        db.query(
            DealClick.province,
            DealClick.city,
            func.count(DealClick.id),
            func.count(func.distinct(DealClick.visitor_id)),
        )
        .filter(DealClick.click_date >= start, DealClick.city != "")
        .group_by(DealClick.province, DealClick.city)
        .order_by(func.count(DealClick.id).desc())
        .limit(20)
        .all()
    )

    def pack(items):
        return [{"platform": p or "未知", "clicks": c, "visitors": v} for p, c, v in items]

    return {
        "days": days,
        "rows": [
            {"date": d, "platform": p or "未知", "clicks": c, "visitors": v}
            for d, p, c, v in rows
        ],
        "by_platform": pack(by_platform),
        "today": pack(today_rows),
        "trend": [{"date": d, "clicks": c, "visitors": v} for d, c, v in trend],
        "devices": [
            {"device": d or "未知", "clicks": c, "visitors": v} for d, c, v in devices
        ],
        "top_ips": [{"ip": ip, "clicks": c, "visitors": v} for ip, c, v in top_ips],
        "provinces": [
            {"province": p, "clicks": c, "visitors": v} for p, c, v in provinces
        ],
        "cities": [
            {"province": p or "未知", "city": ct, "clicks": c, "visitors": v}
            for p, ct, c, v in cities
        ],
    }
