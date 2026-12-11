"""多多进宝（拼多多联盟）适配器。

需要开放平台 client_id/secret 与推广位 pid。凭证缺失时静默返回空。
"""

import hashlib
import logging
import time
from datetime import datetime

import httpx

from ....config import get_settings
from .base import DealItem

log = logging.getLogger("collector.deals.pdd")

GATEWAY = "https://gw-api.pinduoduo.com/api/router"
SEARCH = "pdd.ddk.goods.search"
PROMO = "pdd.ddk.goods.promotion.url.generate"


def _sign(params: dict, secret: str) -> str:
    raw = secret + "".join(f"{k}{params[k]}" for k in sorted(params)) + secret
    return hashlib.md5(raw.encode("utf-8")).hexdigest().upper()


def _post(payload: dict, cfg: dict) -> dict:
    payload["client_id"] = cfg.get("pdd_client_id", "")
    payload["timestamp"] = str(int(time.time()))
    payload["data_type"] = "JSON"
    payload["sign"] = _sign(payload, cfg.get("pdd_client_secret", ""))
    with httpx.Client(timeout=get_settings().collect_timeout) as client:
        resp = client.post(GATEWAY, data=payload)
        resp.raise_for_status()
        return resp.json()


def _yuan(cents) -> float | None:
    try:
        return round(int(cents) / 100, 2)
    except (TypeError, ValueError):
        return None


def _fetch(cfg: dict) -> list[DealItem]:
    client_id = cfg.get("pdd_client_id", "")
    client_secret = cfg.get("pdd_client_secret", "")
    pid = cfg.get("pdd_pid", "")
    if not (client_id and client_secret):
        return []

    try:
        payload = _post(
            {"type": SEARCH, "page": "1", "page_size": "100", "sort_type": "0"}, cfg
        )
    except Exception as exc:
        log.warning("pdd search failed: %s", exc)
        return []

    goods = ((payload.get("goods_search_response") or {}).get("goods_list")) or []
    if not goods:
        return []

    # 批量生成推广链接（有 pid 才有佣金）
    url_map: dict[str, str] = {}
    if pid:
        ids = [str(g.get("goods_id")) for g in goods if g.get("goods_id")]
        try:
            promo = _post(
                {
                    "type": PROMO,
                    "pid": pid,
                    "goods_id_list": ",".join(ids),
                },
                cfg,
            )
            plist = (
                (promo.get("goods_promotion_url_generate_response") or {}).get(
                    "goods_promotion_url_list"
                )
            ) or []
            url_map = {str(p.get("goods_id")): p.get("url") or p.get("short_url") or "" for p in plist}
        except Exception as exc:
            log.warning("pdd promotion url failed: %s", exc)

    out: list[DealItem] = []
    for g in goods:
        gid = g.get("goods_id")
        title = g.get("goods_name") or ""
        if not gid or not title:
            continue
        price = _yuan(g.get("min_group_price"))
        coupon = _yuan(g.get("coupon_discount"))
        promo_url = url_map.get(str(gid), "")
        fallback = f"https://mobile.yangkeduo.com/goods.html?goods_id={gid}"
        out.append(
            DealItem(
                external_id=f"pdd-{gid}",
                title=title,
                url=(promo_url or fallback)[:512],
                image=(g.get("goods_thumbnail_url") or g.get("goods_image_url") or "")[:512],
                summary=(g.get("goods_desc") or "")[:2000],
                price=price,
                price_text=(f"{price:.2f}元" if price is not None else ""),
                original_price=_yuan(g.get("min_normal_price")),
                coupon_amount=coupon,
                mall="拼多多",
                shop_name=(g.get("mall_name") or "")[:128],
                category="",
                kind="deal",
                source="pdd",
                affiliate_url=promo_url[:1024],
                published_at=datetime.now(),
            )
        )
    return out


class PddAdapter:
    key = "pdd"
    label = "多多进宝"

    def fetch(self, config: dict | None = None) -> list[DealItem]:
        return _fetch(config or {})


adapter = PddAdapter()
