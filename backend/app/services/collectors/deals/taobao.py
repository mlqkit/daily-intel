"""淘宝联盟（淘宝客 TOP 接口）适配器。

需要开放平台 appkey/secret 与推广位 adzone_id（未填 adzone_id 时取 PID 末段）。
凭证缺失或接口报错会抛出带原因的错误，由上层透传到管理端，不再静默返回空。
"""

import hashlib
from datetime import datetime

import httpx

from ....config import get_settings
from ....utils.timeutil import now
from .base import DealItem

GATEWAY = "https://eco.taobao.com/router/rest"
METHOD = "taobao.tbk.dg.material.optional"


def _resolve_adzone_id(cfg: dict) -> str:
    """adzone_id 优先取配置；只填了推广位 PID 时取 PID 最后一段（mm_xx_xx_数字）。"""
    adzone_id = (cfg.get("taobao_adzone_id") or "").strip()
    if adzone_id:
        return adzone_id
    pid = (cfg.get("taobao_pid") or "").strip()
    parts = pid.split("_")
    if len(parts) == 4 and parts[3].isdigit():
        return parts[3]
    return ""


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
    app_key = (cfg.get("taobao_app_key") or "").strip()
    app_secret = (cfg.get("taobao_app_secret") or "").strip()
    adzone_id = _resolve_adzone_id(cfg)
    missing = [
        label
        for label, value in (
            ("App Key", app_key),
            ("App Secret", app_secret),
            ("adzone_id / 推广位 PID", adzone_id),
        )
        if not value
    ]
    if missing:
        raise RuntimeError("淘宝联盟凭证不完整，缺少：" + "、".join(missing))

    params = {
        "method": METHOD,
        "app_key": app_key,
        "sign_method": "md5",
        "timestamp": now().strftime("%Y-%m-%d %H:%M:%S"),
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
    except httpx.HTTPStatusError as exc:
        raise RuntimeError(f"淘宝联盟 HTTP {exc.response.status_code}") from exc
    except Exception as exc:
        raise RuntimeError(f"淘宝联盟请求失败：{exc}") from exc

    error = payload.get("error_response")
    if isinstance(error, dict):
        detail = error.get("sub_msg") or error.get("msg") or "未知错误"
        raise RuntimeError(f"淘宝联盟接口错误 {error.get('code', '')}：{detail}")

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
                published_at=now(),
            )
        )
    return out


class TaobaoAdapter:
    key = "taobao"
    label = "淘宝联盟"

    def fetch(self, config: dict | None = None) -> list[DealItem]:
        return _fetch(config or {})


adapter = TaobaoAdapter()
