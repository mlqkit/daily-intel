"""多多进宝（拼多多联盟）适配器。

需要开放平台 client_id/secret，推广位 pid 可选（不填则不带佣金链）。
凭证缺失或接口报错会抛出带原因的错误，由上层透传到管理端。
"""

import hashlib
import json
import logging
import time
from datetime import datetime

import httpx

from ....config import get_settings
from ....utils.timeutil import from_timestamp, now
from .base import DealItem

log = logging.getLogger("collector.deals.pdd")

GATEWAY = "https://gw-api.pinduoduo.com/api/router"
SEARCH = "pdd.ddk.goods.search"
PROMO = "pdd.ddk.goods.promotion.url.generate"


def _client() -> httpx.Client:
    """境外服务器默认强制 IPv4，避免 IPv6/握手超时。"""
    if get_settings().tbk_force_ipv4:
        transport = httpx.HTTPTransport(local_address="0.0.0.0")
    else:
        transport = httpx.HTTPTransport()
    timeout = get_settings().collect_timeout
    return httpx.Client(
        transport=transport, timeout=httpx.Timeout(timeout, connect=min(timeout, 6))
    )


def _sign(params: dict, secret: str) -> str:
    raw = secret + "".join(f"{k}{params[k]}" for k in sorted(params)) + secret
    return hashlib.md5(raw.encode("utf-8")).hexdigest().upper()


def _post(payload: dict, cfg: dict) -> dict:
    payload["client_id"] = cfg.get("pdd_client_id", "")
    payload["timestamp"] = str(int(time.time()))
    payload["data_type"] = "JSON"
    payload["sign"] = _sign(payload, cfg.get("pdd_client_secret", ""))
    with _client() as client:
        resp = client.post(GATEWAY, data=payload)
        resp.raise_for_status()
        return resp.json()


def call_api(cfg: dict, payload: dict) -> dict:
    """供订单同步等模块复用带签名的网关调用。"""
    return _post(payload, cfg)


def _error_text(payload: dict) -> str:
    error = payload.get("error_response") or {}
    code = error.get("error_code") or error.get("sub_code") or ""
    detail = error.get("error_msg") or error.get("sub_msg") or "未知错误"
    return f"{code}：{detail}" if code else str(detail)


def _yuan(cents) -> float | None:
    try:
        return round(int(cents) / 100, 2)
    except (TypeError, ValueError):
        return None


def _ts(value) -> datetime | None:
    try:
        return from_timestamp(int(value))
    except (TypeError, ValueError):
        return None


def _fetch(cfg: dict) -> list[DealItem]:
    client_id = (cfg.get("pdd_client_id") or "").strip()
    client_secret = (cfg.get("pdd_client_secret") or "").strip()
    pid = (cfg.get("pdd_pid") or "").strip()
    missing = [
        label
        for label, value in (("Client ID", client_id), ("Client Secret", client_secret))
        if not value
    ]
    if missing:
        raise RuntimeError("多多进宝凭证不完整，缺少：" + "、".join(missing))

    try:
        payload = _post(
            {"type": SEARCH, "page": "1", "page_size": "100", "sort_type": "0"}, cfg
        )
    except Exception as exc:
        raise RuntimeError(f"多多进宝请求失败：{exc}") from exc

    if isinstance(payload.get("error_response"), dict):
        raise RuntimeError("多多进宝接口错误 " + _error_text(payload))

    goods = ((payload.get("goods_search_response") or {}).get("goods_list")) or []
    if not goods:
        return []

    # 批量生成推广链接（有 pid 才有佣金）
    url_map: dict[str, str] = {}
    if pid:
        ids = [str(g.get("goods_id")) for g in goods if g.get("goods_id")]
        signs = [str(g.get("goods_sign")) for g in goods if g.get("goods_sign")]
        promo_payload = {"type": PROMO, "p_id": pid}
        # goods_id_list 已逐步下线，优先使用 goods_sign_list
        if signs:
            promo_payload["goods_sign_list"] = json.dumps(signs)
        else:
            promo_payload["goods_id_list"] = json.dumps(ids)
        try:
            promo = _post(promo_payload, cfg)
            if isinstance(promo.get("error_response"), dict):
                log.warning("pdd promotion url failed: %s", _error_text(promo))
            else:
                plist = (
                    (promo.get("goods_promotion_url_generate_response") or {}).get(
                        "goods_promotion_url_list"
                    )
                ) or []
                url_map = {
                    str(p.get("goods_id")): p.get("url") or p.get("short_url") or ""
                    for p in plist
                }
        except Exception as exc:
            log.warning("pdd promotion url failed: %s", exc)

    out: list[DealItem] = []
    for g in goods:
        gid = g.get("goods_id")
        title = g.get("goods_name") or ""
        if not gid or not title:
            continue
        coupon_start = _ts(g.get("coupon_start_time"))
        coupon_end = _ts(g.get("coupon_end_time"))
        if coupon_end is not None and coupon_end < now():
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
                coupon_start=coupon_start,
                coupon_end=coupon_end,
                start_at=coupon_start,
                end_at=coupon_end,
                published_at=now(),
            )
        )
    return out


class PddAdapter:
    key = "pdd"
    label = "多多进宝"

    def fetch(self, config: dict | None = None) -> list[DealItem]:
        return _fetch(config or {})


adapter = PddAdapter()
