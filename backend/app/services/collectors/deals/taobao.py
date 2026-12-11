"""淘宝联盟（淘宝客 TOP 接口）适配器。

需要开放平台 appkey/secret 与推广位 adzone_id。凭证缺失时静默返回空，
便于先跑通框架、后续在 .env 填入即可生效。
"""

import hashlib
import logging
from datetime import datetime

import httpx

from ....config import get_settings
from .base import DealItem

log = logging.getLogger("collector.deals.taobao")

GATEWAY = "https://eco.taobao.com/router/rest"
METHOD = "taobao.tbk.dg.material.optional"


def _sign(params: dict, secret: str) -> str:
    raw = secret + "".join(f"{k}{params[k]}" for k in sorted(params)) + secret
    return hashlib.md5(raw.encode("utf-8")).hexdigest().upper()


def _to_float(value) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _parse_dt(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.strptime(value, "%Y-%m-%d %H:%M:%S")
    except ValueError:
        return None


def _fetch(cfg: dict) -> list[DealItem]:
    app_key = cfg.get("taobao_app_key", "")
    app_secret = cfg.get("taobao_app_secret", "")
    adzone_id = cfg.get("taobao_adzone_id", "")
    if not (app_key and app_secret and adzone_id):
        return []

    params = {
        "method": METHOD,
        "app_key": app_key,
        "sign_method": "md5",
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "format": "json",
        "v": "2.0",
        "adzone_id": adzone_id,
        "page_no": "1",
        "page_size": "100",
    }
    params["sign"] = _sign(params, app_secret)

    try:
        with httpx.Client(timeout=get_settings().collect_timeout) as client:
            resp = client.post(GATEWAY, data=params)
            resp.raise_for_status()
            payload = resp.json()
    except Exception as exc:
        log.warning("taobao tbk fetch failed: %s", exc)
        return []

    body = payload.get("tbk_dg_material_optional_response") or {}
    items = ((body.get("result_list") or {}).get("map_data")) or []

    out: list[DealItem] = []
    for it in items:
        item_id = it.get("item_id") or it.get("num_iid")
        title = it.get("title") or ""
        if not item_id or not title:
            continue
        price = _to_float(it.get("zk_final_price"))
        coupon = _to_float(it.get("coupon_amount"))
        url = it.get("coupon_share_url") or it.get("click_url") or it.get("item_url") or ""
        if url.startswith("//"):
            url = "https:" + url
        out.append(
            DealItem(
                external_id=f"tb-{item_id}",
                title=title,
                url=url[:512],
                image=(it.get("pict_url") or "")[:512],
                summary=(it.get("item_description") or "")[:2000],
                price=price,
                price_text=(f"{price:.2f}元" if price is not None else ""),
                original_price=_to_float(it.get("reserve_price")),
                coupon_amount=coupon,
                mall="淘宝",
                shop_name=(it.get("shop_title") or it.get("nick") or "")[:128],
                category=(it.get("cat_name") or "")[:64],
                kind="deal",
                source="taobao",
                affiliate_url=url[:1024],
                coupon_start=_parse_dt(it.get("coupon_start_time")),
                coupon_end=_parse_dt(it.get("coupon_end_time")),
                published_at=datetime.now(),
            )
        )
    return out


class TaobaoAdapter:
    key = "taobao"
    label = "淘宝联盟"

    def fetch(self, config: dict | None = None) -> list[DealItem]:
        return _fetch(config or {})


adapter = TaobaoAdapter()
