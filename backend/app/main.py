import logging
import os
import time
from contextlib import asynccontextmanager

from apscheduler.schedulers.background import BackgroundScheduler
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from .config import get_settings
from .db import SessionLocal, ensure_database, init_models
from .models import GeoCache, RssSource
from .routers import admin, deals, flash, fuel, market, rss, stats
from .services import collector, tracking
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


def seed_rss_sources() -> None:
    db = SessionLocal()
    try:
        if db.query(RssSource).count() == 0:
            db.add_all([RssSource(**item) for item in DEFAULT_RSS_SOURCES])
            db.commit()
            log.info("seeded %s default rss sources", len(DEFAULT_RSS_SOURCES))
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


@asynccontextmanager
async def lifespan(app: FastAPI):
    ensure_database()
    init_models()
    seed_rss_sources()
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
        for result in collector.run_all():
            log.info("startup collect: %s", result)

    scheduler.add_job(collector.run, "interval", minutes=2, args=["flash"], id="flash")
    scheduler.add_job(collector.run, "interval", minutes=3, args=["quotes"], id="quotes")
    scheduler.add_job(collector.run, "interval", minutes=3, args=["gold_cn"], id="gold_cn")
    scheduler.add_job(collector.run, "interval", minutes=30, args=["deals"], id="deals")
    scheduler.add_job(collector.run, "interval", minutes=20, args=["rss"], id="rss")
    scheduler.add_job(collector.run, "interval", hours=6, args=["fuel"], id="fuel")
    scheduler.add_job(collector.run, "cron", hour=7, args=["kline"], id="kline")
    scheduler.start()
    log.info("scheduler started")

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
