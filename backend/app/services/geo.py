"""IP 归属地解析：基于本地 ip2region xdb 离线库，不发起任何网络请求。"""

import ipaddress
import logging
from functools import lru_cache
from pathlib import Path

import ip2region.searcher as ip2region_searcher
import ip2region.util as ip2region_util

from ..config import get_settings
from .collectors.fuel import ALIASES

log = logging.getLogger("geo")
settings = get_settings()

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
DEFAULT_DB_PATH = DATA_DIR / "ip2region_v4.xdb"
VALID_PROVINCES = set(ALIASES.values())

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
    """内网、回环、保留、CGNAT 等非公网地址不算可定位 IP。"""
    try:
        addr = ipaddress.ip_address((ip or "").strip())
    except ValueError:
        return True
    if isinstance(addr, ipaddress.IPv6Address) and addr.ipv4_mapped:
        addr = addr.ipv4_mapped
    return not addr.is_global


def _db_path(version: int) -> Path:
    """自定义路径以 v4 库为基准，v6 库取同目录下的 ip2region_v6.xdb。"""
    base = Path(settings.ip2region_db_path) if settings.ip2region_db_path else DEFAULT_DB_PATH
    if version == 4:
        return base
    return base.with_name("ip2region_v6.xdb")


@lru_cache(maxsize=2)
def _searcher(version: int):
    """按 IP 版本惰性加载 xdb 到内存，整个进程只读一次。"""
    path = _db_path(version)
    if not path.is_file():
        # v6 库为可选，未放置时纯 IPv6 访客回退默认省份即可
        (log.info if version == 6 else log.warning)(
            "ip2region v%d db not found: %s", version, path
        )
        return None
    try:
        buffer = path.read_bytes()
        version_obj = ip2region_util.IPv4 if version == 4 else ip2region_util.IPv6
        return ip2region_searcher.new_with_buffer(version_obj, buffer)
    except Exception:
        log.exception("load ip2region v%d db failed: %s", version, path)
        return None


def _search(ip: str) -> tuple[str, str, str]:
    """返回 (国家, 省份, 城市)；查不到时返回空串。"""
    try:
        addr = ipaddress.ip_address(ip)
    except ValueError:
        return "", "", ""
    if isinstance(addr, ipaddress.IPv6Address) and addr.ipv4_mapped:
        addr = addr.ipv4_mapped

    searcher = _searcher(addr.version)
    if searcher is None:
        return "", "", ""
    try:
        region = searcher.search(str(addr))
    except Exception:
        log.debug("ip2region lookup failed for %s", ip, exc_info=True)
        return "", "", ""

    if not region:
        return "", "", ""
    # 格式：国家|省份|城市|ISP|国家代码
    parts = region.split("|")
    parts += [""] * (3 - len(parts))
    return parts[0], parts[1], parts[2]


def _normalize_city(name: str, province: str = "") -> str:
    """城市短名：去掉「市」后缀，直辖市与县/市辖区类占位回退到省名。"""
    name = (name or "").strip()
    if not name or name in ("市辖区", "县", "省直辖县级行政区划", "自治区直辖县级行政区划"):
        return province
    if name.endswith("市") and len(name) > 2:
        name = name[:-1]
    return name


def location_for_ip(ip: str) -> tuple[str, str]:
    """返回国内可识别的 (省份短名, 城市短名)；内网/境外/无效 IP 返回空串。"""
    ip = (ip or "").strip()
    if not ip or is_private(ip):
        return "", ""
    country, region, city = _search(ip)
    if country != "中国":
        return "", ""
    province = normalize_province(region)
    if province not in VALID_PROVINCES:
        return "", ""
    return province, _normalize_city(city, province)


def province_for_ip(ip: str) -> str:
    """只返回识别出的国内省份短名；内网/境外/无效 IP 返回空串。"""
    return location_for_ip(ip)[0]


def resolve_ip(ip: str) -> dict:
    ip = (ip or "").strip()
    if not ip or is_private(ip):
        return {
            "ip": ip,
            "country": "本地",
            "province": settings.default_province,
            "city": "",
            "detected": False,
        }

    country, region, city = _search(ip)
    province = ""
    if country == "中国":
        normalized = normalize_province(region)
        if normalized in VALID_PROVINCES:
            province = normalized
    if not province:
        log.debug("geo lookup failed for %s (country=%r region=%r)", ip, country, region)
        return {
            "ip": ip,
            "country": country or "未知",
            "province": settings.default_province,
            "city": city,
            "detected": False,
        }
    return {
        "ip": ip,
        "country": country,
        "province": province,
        "city": city,
        "detected": True,
    }
