"""统一时区：所有入库时间为配置时区（默认中国）的本地时间。"""

import logging
from datetime import datetime
from zoneinfo import ZoneInfo

from ..config import get_settings

_settings = get_settings()
TZ = ZoneInfo(_settings.tz_name)


class TZFormatter(logging.Formatter):
    """让日志时间也走配置时区，避免国外服务器上日志与数据对不上。"""

    def converter(self, timestamp):  # noqa: D102 - logging 钩子
        return datetime.fromtimestamp(timestamp, TZ).timetuple()


def setup_logging(level: int = logging.INFO) -> None:
    handler = logging.StreamHandler()
    handler.setFormatter(
        TZFormatter("%(asctime)s %(levelname)s %(name)s: %(message)s")
    )
    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(level)


def now() -> datetime:
    """当前时间，去掉 tzinfo 后入库，避免 MySQL/TiDB 的时区转换。"""
    return datetime.now(TZ).replace(tzinfo=None)


def to_aware(dt: datetime | None) -> datetime | None:
    """给库里的裸时间补上配置时区，序列化时带偏移量。"""
    if dt is None:
        return None
    return dt.replace(tzinfo=TZ)


def from_timestamp(ts: float) -> datetime:
    """UTC 时间戳转配置时区本地时间。"""
    return datetime.fromtimestamp(ts, TZ).replace(tzinfo=None)
