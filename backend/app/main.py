import logging
import os
import threading
import time
from contextlib import asynccontextmanager

from apscheduler.schedulers.background import BackgroundScheduler
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from .config import get_settings
from .db import SessionLocal, ensure_database, init_models
from .models import DealCategory, GeoCache, RssSource
from .routers import admin, admin_deals, admin_orders, deals, flash, fuel, market, rss, stats
from .services import collector, tracking
from .services.deal_config import load_deal_config
from .utils.timeutil import now, setup_logging

log = logging.getLogger("app")
settings = get_settings()

# 让进程内的日志按配置时区输出，避免国外服务器上日志与数据对不上
os.environ.setdefault("TZ", settings.tz_name)
try:
    time.tzset()
except AttributeError:
    pass
setup_logging()

scheduler = BackgroundScheduler(timezone=settings.tz_name)

# 首次启动写入的默认 RSS 源，管理端可改可删
DEFAULT_RSS_SOURCES = [
    {"name": "少数派", "url": "https://sspai.com/feed", "category": "科技"},
    {"name": "阮一峰的网络日志", "url": "https://www.ruanyifeng.com/blog/atom.xml", "category": "技术"},
    {"name": "IT之家", "url": "https://www.ithome.com/rss/", "category": "科技"},
    {"name": "开源中国", "url": "https://www.oschina.net/news/rss", "category": "技术"},
]

# 福利分类种子：deal=网购优惠，freebie=白嫖资源，后台可改
DEFAULT_DEAL_CATEGORIES = [
    {"name": "数码", "kind": "deal", "sort": 10},
    {"name": "家电", "kind": "deal", "sort": 20},
    {"name": "食品", "kind": "deal", "sort": 30},
    {"name": "服饰", "kind": "deal", "sort": 40},
    {"name": "日用", "kind": "deal", "sort": 50},
    {"name": "美妆", "kind": "deal", "sort": 60},
    {"name": "母婴", "kind": "deal", "sort": 70},
    {"name": "图书", "kind": "deal", "sort": 80},
    {"name": "域名", "kind": "freebie", "sort": 110},
    {"name": "服务器", "kind": "freebie", "sort": 120},
    {"name": "VPS", "kind": "freebie", "sort": 130},
    {"name": "云资源", "kind": "freebie", "sort": 140},
    {"name": "软件", "kind": "freebie", "sort": 150},
    {"name": "会员", "kind": "freebie", "sort": 160},
    {"name": "流量", "kind": "freebie", "sort": 170},
    {"name": "学习", "kind": "freebie", "sort": 180},
    {"name": "API额度", "kind": "freebie", "sort": 190},
]


def seed_rss_sources() -> None:
    db = SessionLocal()
    try:
        if db.query(RssSource).count() == 0:
            db.add_all([RssSource(**item) for item in DEFAULT_RSS_SOURCES])
            db.commit()
            log.info("seeded %s default rss sources", len(DEFAULT_RSS_SOURCES))
    finally:
        db.close()


def seed_deal_categories() -> None:
    db = SessionLocal()
    try:
        if db.query(DealCategory).count() == 0:
            db.add_all([DealCategory(**item) for item in DEFAULT_DEAL_CATEGORIES])
            db.commit()
            log.info("seeded %s deal categories", len(DEFAULT_DEAL_CATEGORIES))
    finally:
        db.close()


def _province_for_ip(ip: str) -> str:
    """访问统计只需要省份，命中缓存则不请求外网。"""
    from .services.geo import is_private, normalize_province

    if not ip or is_private(ip):
        return ""
    db = SessionLocal()
    try:
        cached = db.get(GeoCache, ip)
        if cached and cached.province:
            return normalize_province(cached.province)
    finally:
        db.close()
    return ""


def _startup_collect() -> None:
    """启动采集放后台线程：避免 uvicorn 迟迟不接请求，部署后站点长时间 502。"""
    try:
        for result in collector.run_all():
            log.info("startup collect: %s", result)
    except Exception:
        log.exception("startup collect failed")


@asynccontextmanager
async def lifespan(app: FastAPI):
    ensure_database()
    init_models()
    seed_rss_sources()
    seed_deal_categories()
    backfilled = collector.backfill_deal_fingerprints()
    if backfilled:
        log.info("backfilled %s deal fingerprints", backfilled)
    log.info(
        "database ready at %s:%s/%s, timezone=%s",
        settings.db_host,
        settings.db_port,
        settings.db_name,
        settings.tz_name,
    )

    if settings.collect_on_startup:
        threading.Thread(
            target=_startup_collect, name="startup-collect", daemon=True
        ).start()

    db = SessionLocal()
    try:
        deal_cfg = load_deal_config(db)
    finally:
        db.close()
    try:
        deals_minutes = max(5, int(deal_cfg.get("deals_interval_minutes") or 30))
    except (TypeError, ValueError):
        deals_minutes = 30

    scheduler.add_job(collector.run, "interval", minutes=2, args=["flash"], id="flash")
    scheduler.add_job(collector.run, "interval", minutes=3, args=["quotes"], id="quotes")
    scheduler.add_job(collector.run, "interval", minutes=3, args=["gold_cn"], id="gold_cn")
    scheduler.add_job(
        collector.run, "interval", minutes=deals_minutes, args=["deals"], id="deals"
    )
    scheduler.add_job(
        collector.run_orders, "interval", minutes=30, id="pdd_orders"
    )
    scheduler.add_job(collector.run, "interval", minutes=20, args=["rss"], id="rss")
    scheduler.add_job(collector.run, "interval", hours=6, args=["fuel"], id="fuel")
    scheduler.add_job(collector.run, "cron", hour=7, args=["kline"], id="kline")
    scheduler.add_job(
        collector.run, "cron", hour=4, minute=10, args=["cleanup"], id="cleanup"
    )
    scheduler.start()
    collector.bind_scheduler(scheduler)
    log.info("scheduler started, deals every %s minutes", deals_minutes)

    yield

    scheduler.shutdown(wait=False)


app = FastAPI(title="每日情报台 API", version="1.1.0", lifespan=lifespan)

origins = [o.strip() for o in settings.cors_origins.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(flash.router)
app.include_router(deals.router)
app.include_router(market.router)
app.include_router(fuel.router)
app.include_router(rss.router)
app.include_router(rss.admin)
app.include_router(stats.router)
app.include_router(admin.router)
app.include_router(admin_deals.router)
app.include_router(admin_orders.router)


@app.post("/api/track")
async def track(request: Request):
    """前端每次路由切换上报一次，比中间件更准确（不受 SPA 静态资源干扰）。"""
    payload = {}
    try:
        payload = await request.json()
    except Exception:
        payload = {}

    path = str(payload.get("path") or "/")[:255]
    ua = request.headers.get("user-agent", "")
    if not tracking.should_track(path, "GET", ua):
        return {"ok": False, "reason": "skipped"}

    db = SessionLocal()
    try:
        from .utils.request import client_ip

        ip = client_ip(request)
        tracking.record(db, request, path, province=_province_for_ip(ip))
        return {"ok": True}
    finally:
        db.close()


@app.get("/api")
def root():
    return {"name": "每日情报台 API", "docs": "/docs", "timezone": settings.tz_name}
