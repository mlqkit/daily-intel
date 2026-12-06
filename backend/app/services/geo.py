"""IP 归属地解析：缓存优先，国内源优先，境外源兜底，失败回退默认省份。"""

import logging
from datetime import datetime, timedelta

import httpx
from sqlalchemy.orm import Session

from ..config import get_settings
from ..models import GeoCache
from .collectors.fuel import ALIASES

log = logging.getLogger("geo")
settings = get_settings()

PRIVATE_PREFIXES = (
    "127.",
    "10.",
    "192.168.",
    "172.16.",
    "172.17.",
    "172.18.",
    "172.19.",
    "172.2",
    "172.30.",
    "172.31.",
    "::1",
    "localhost",
)

# 省名后缀，剥掉后与 ALIASES 的短名对齐
PROVINCE_SUFFIX = ("维吾尔自治区", "壮族自治区", "回族自治区", "特别行政区", "自治区", "省", "市")


def normalize_province(name: str) -> str:
    if not name:
        return ""
    name = name.strip()
    if name in ALIASES:
        return ALIASES[name]

    cleaned = name
    for suffix in PROVINCE_SUFFIX:
        if cleaned.endswith(suffix):
            cleaned = cleaned[: -len(suffix)]
            break
    if cleaned in ALIASES:
        return ALIASES[cleaned]

    # 兜底：双向包含匹配，覆盖「内蒙古自治区」「广西壮族自治区」这类
    for key in ALIASES:
        if key in name:
            return ALIASES[key]
    return cleaned


def is_private(ip: str) -> bool:
    return any(ip.startswith(p) for p in PRIVATE_PREFIXES)


def _from_pconline(ip: str) -> tuple[str, str, str] | None:
    """太平洋电脑网，国内可直连，返回中文省名。"""
    url = f"https://whois.pconline.com.cn/ipJson.jsp?ip={ip}&json=true"
    try:
        with httpx.Client(timeout=4) as client:
            resp = client.get(url)
        data = resp.json() if resp.text.strip().startswith("{") else None
        if data is None:
            data = resp.json(content=resp.content.decode("gbk", errors="ignore"))
        if data.get("err"):
            return None
        return "中国", data.get("pro", ""), data.get("city", "")
    except Exception:
        return None


def _from_ipapi(ip: str) -> tuple[str, str, str] | None:
    """ip-api，境外服务，中文结果，作为兜底。"""
    url = f"http://ip-api.com/json/{ip}?lang=zh-CN&fields=status,country,regionName,city"
    try:
        with httpx.Client(timeout=5) as client:
            data = client.get(url).json()
        if data.get("status") == "success":
            return data.get("country", ""), data.get("regionName", ""), data.get("city", "")
    except Exception:
        pass
    return None


def _fetch_remote(ip: str) -> tuple[str, str, str]:
    for provider in (_from_pconline, _from_ipapi):
        result = provider(ip)
        if result and result[1]:
            return result
    return "", "", ""


def resolve_ip(db: Session, ip: str) -> dict:
    ip = (ip or "").strip()
    if not ip or is_private(ip):
        return {
            "ip": ip,
            "country": "本地",
            "province": settings.default_province,
            "city": "",
            "detected": False,
        }

    cached = db.get(GeoCache, ip)
    if cached and datetime.now() - cached.updated_at < timedelta(
        hours=settings.geo_cache_hours
    ):
        province = normalize_province(cached.province)
        if province:
            return {
                "ip": ip,
                "country": cached.country,
                "province": province,
                "city": cached.city,
                "detected": True,
            }

    country, region, city = _fetch_remote(ip)
    province = normalize_province(region) if country == "中国" else ""

    if not cached:
        cached = GeoCache(ip=ip)
        db.add(cached)
    cached.country = country
    cached.province = region
    cached.city = city
    cached.updated_at = datetime.now()
    db.commit()

    if not province:
        log.warning("geo lookup failed for %s (region=%r)", ip, region)

    return {
        "ip": ip,
        "country": country or "未知",
        "province": province or settings.default_province,
        "city": city,
        "detected": bool(province),
    }
