"""福利采集：按启用的适配器拉取并归一化为统一字典列表。"""

import logging

from ....config import get_settings
from .registry import ADAPTERS, SOURCE_LABELS

log = logging.getLogger("collector.deals")

__all__ = ["ADAPTERS", "SOURCE_LABELS", "fetch_deals"]


def _enabled_keys(config: dict | None) -> list[str]:
    if config is not None and "deals_sources" in config:
        raw = config["deals_sources"]
    else:
        raw = get_settings().deals_sources
    return [s.strip() for s in raw.split(",") if s.strip()]


def fetch_deals(sources: list[str] | None = None, config: dict | None = None) -> list[dict]:
    keys = sources if sources is not None else _enabled_keys(config)
    cfg = config or {}
    out: list[dict] = []
    for key in keys:
        adapter = ADAPTERS.get(key)
        if adapter is None:
            continue
        try:
            out.extend(item.to_dict() for item in adapter.fetch(cfg))
        except Exception as exc:  # 单个源失败不影响其它源
            log.warning("deals source %s failed: %s", key, exc)
    return out
