"""访问统计：只记录前端页面浏览，不记录 API 与静态资源。"""

import logging
import re

from fastapi import Request
from sqlalchemy.orm import Session

from ..config import get_settings
from ..models import PageView
from ..utils.request import client_ip
from ..utils.timeutil import now

settings = get_settings()
log = logging.getLogger("track")

# 前端路由 -> 可读标题，避免把英文路径写进统计
PAGE_TITLES = {
    "/": "首页",
    "/flash": "情报快讯",
    "/deals": "羊毛福利",
    "/gold": "今日黄金",
    "/fuel": "各地油价",
    "/admin": "管理端",
}

BOT_RE = re.compile(
    r"bot|spider|crawl|slurp|bingpreview|facebookexternalhit|curl|wget|python-requests|httpx",
    re.I,
)


def parse_ua(ua: str) -> tuple[str, str, str]:
    """返回 (设备, 浏览器, 系统)，够用即可，不追求完备。"""
    ua = ua or ""
    lower = ua.lower()

    if "ipad" in lower or ("android" in lower and "mobile" not in lower):
        device = "tablet"
    elif "mobile" in lower or "iphone" in lower or "android" in lower:
        device = "mobile"
    else:
        device = "desktop"

    if "edg/" in lower:
        browser = "Edge"
    elif "opr/" in lower or "opera" in lower:
        browser = "Opera"
    elif "firefox/" in lower:
        browser = "Firefox"
    elif "chrome/" in lower or "crios/" in lower:
        browser = "Chrome"
    elif "safari/" in lower:
        browser = "Safari"
    else:
        browser = "Other"

    if "windows" in lower:
        os_name = "Windows"
    elif "android" in lower:
        os_name = "Android"
    elif "iphone" in lower or "ipad" in lower or "ios" in lower:
        os_name = "iOS"
    elif "mac os" in lower or "macintosh" in lower:
        os_name = "macOS"
    elif "linux" in lower:
        os_name = "Linux"
    else:
        os_name = "Other"

    return device, browser, os_name


def should_track(path: str, method: str, ua: str) -> bool:
    if not settings.track_enabled or method != "GET":
        return False
    if any(path.startswith(p) for p in settings.skip_prefixes):
        return False
    if BOT_RE.search(ua or ""):
        return False
    return True


def record(
    db: Session,
    request: Request,
    path: str,
    province: str = "",
    country: str = "",
) -> None:
    ua = request.headers.get("user-agent", "")
    visitor = request.headers.get("x-visitor-id") or ""
    session = request.headers.get("x-session-id") or ""
    device, browser, os_name = parse_ua(ua)

    db.add(
        PageView(
            path=path[:255],
            title=PAGE_TITLES.get(path, path)[:128],
            referrer=(request.headers.get("referer") or "")[:500],
            visitor_id=visitor[:64] or f"ip-{client_ip(request)}"[:64],
            session_id=session[:64],
            ip=client_ip(request)[:64],
            province=province[:32],
            country=country[:32],
            user_agent=ua[:500],
            device=device,
            browser=browser,
            os=os_name,
            created_at=now(),
        )
    )
    try:
        db.commit()
    except Exception as exc:
        db.rollback()
        log.warning("track failed: %s", exc)
