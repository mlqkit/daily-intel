"""淘宝联盟（淘宝客 TOP 接口）适配器。

使用新一代「物料精选升级版」接口 taobao.tbk.dg.material.recommend
（旧版 taobao.tbk.dg.material.optional 已于 2024-01-31 下线）。

需要开放平台 appkey/secret 与推广位 adzone_id（未填 adzone_id 时取 PID 末段）。
物料库 material_id 可在后台配置，默认 3756（好券直播-综合）。
凭证缺失或接口报错会抛出带原因的错误，由上层透传到管理端，不再静默返回空。
"""

import hashlib
import logging
from datetime import datetime

import httpx

from ....config import get_settings
from ....utils.timeutil import now
from .base import DealItem

log = logging.getLogger("collector.deals.taobao")

# 淘宝网关有两个入口，境外服务器到 eco 域名有时握手超时，回落到 gw 再试一次
GATEWAYS = (
    "https://eco.taobao.com/router/rest",
    "https://gw.api.taobao.com/router/rest",
)
METHOD = "taobao.tbk.dg.material.recommend"
DEFAULT_MATERIAL_ID = "3756"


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
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M:%S.%f", "%Y-%m-%d"):
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            continue
    return None


def _as_list(value, *keys) -> list:
    """TOP 返回的列表字段可能是数组，也可能包在 {key: [...]} 结构里。"""
    if isinstance(value, list):
        return value
    if isinstance(value, dict):
        for key in keys:
            inner = value.get(key)
            if isinstance(inner, list):
                return inner
        for inner in value.values():
            if isinstance(inner, list):
                return inner
    return []


def _pick_coupon(price_info: dict) -> tuple[float | None, datetime | None, datetime | None]:
    """从优惠路径中取优惠券金额与起止时间。"""
    paths = _as_list(
        price_info.get("final_promotion_path_list"),
        "promotion_path",
        "promotion_path_list",
        "map_data",
    )
    for path in paths:
        if not isinstance(path, dict):
            continue
        fee = _to_float(path.get("promotion_fee"))
        if fee is None:
            continue
        return (
            fee,
            _parse_dt(path.get("promotion_start_time")),
            _parse_dt(path.get("promotion_end_time")),
        )
    return None, None, None


def _client(timeout: int) -> httpx.Client:
    """境外服务器默认强制 IPv4，避开 IPv6/握手超时；HTTPS_PROXY 环境变量自动生效。"""
    if get_settings().tbk_force_ipv4:
        transport = httpx.HTTPTransport(local_address="0.0.0.0")
    else:
        transport = httpx.HTTPTransport()
    return httpx.Client(
        transport=transport,
        timeout=httpx.Timeout(timeout, connect=min(timeout, 6)),
    )


def _request(params: dict) -> dict:
    """依次尝试淘宝的两个网关入口，全部失败时汇总原因。"""
    timeout = get_settings().collect_timeout
    failures: list[str] = []
    for gateway in GATEWAYS:
        host = gateway.split("/")[2]
        try:
            with _client(timeout) as client:
                resp = client.post(gateway, data=params)
                resp.raise_for_status()
                return resp.json()
        except httpx.HTTPStatusError as exc:
            failures.append(f"{host} HTTP {exc.response.status_code}")
        except Exception as exc:
            failures.append(f"{host} {exc}")
    log.warning("taobao gateways failed: %s", failures)
    raise RuntimeError(
        "淘宝联盟请求失败："
        + "；".join(failures)
        + "（如服务器在境外，请检查出口网络或配置 HTTPS_PROXY 代理）"
    )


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

    material_id = (cfg.get("taobao_material_id") or "").strip() or DEFAULT_MATERIAL_ID
    params = {
        "method": METHOD,
        "app_key": app_key,
        "sign_method": "md5",
        "timestamp": now().strftime("%Y-%m-%d %H:%M:%S"),
        "format": "json",
        "v": "2.0",
        "adzone_id": adzone_id,
        "material_id": material_id,
        "page_no": "1",
        "page_size": "100",
    }
    params["sign"] = _sign(params, app_secret)

    payload = _request(params)

    error = payload.get("error_response")
    if isinstance(error, dict):
        code = error.get("code", "")
        sub_code = error.get("sub_code")
        detail = error.get("sub_msg") or error.get("msg") or "未知错误"
        label = f"{code}/{sub_code}" if sub_code else str(code)
        raise RuntimeError(f"淘宝联盟接口错误 {label}：{detail}")

    body = payload.get("tbk_dg_material_recommend_response")
    if not isinstance(body, dict):
        raise RuntimeError("淘宝联盟返回结构异常：缺少 tbk_dg_material_recommend_response")
    items = _as_list(body.get("result_list") or {}, "map_data")

    out: list[DealItem] = []
    for it in items:
        if not isinstance(it, dict):
            continue
        basic = it.get("item_basic_info") or {}
        price_info = it.get("price_promotion_info") or {}
        publish = it.get("publish_info") or {}
        item_id = it.get("item_id") or basic.get("item_id") or it.get("num_iid")
        title = basic.get("title") or it.get("title") or ""
        if not item_id or not title:
            continue
        price = _to_float(price_info.get("zk_final_price"))
        coupon, coupon_start, coupon_end = _pick_coupon(price_info)
        url = (
            publish.get("coupon_share_url")
            or publish.get("click_url")
            or it.get("coupon_share_url")
            or ""
        )
        if url.startswith("//"):
            url = "https:" + url
        summary = basic.get("sub_title") or basic.get("short_title") or ""
        category = basic.get("category_name") or basic.get("level_one_category_name") or ""
        out.append(
            DealItem(
                external_id=f"tb-{item_id}",
                title=title,
                url=url[:512],
                image=(basic.get("pict_url") or "")[:512],
                summary=summary[:2000],
                price=price,
                price_text=(f"{price:.2f}元" if price is not None else ""),
                original_price=_to_float(price_info.get("reserve_price")),
                coupon_amount=coupon,
                mall="淘宝",
                shop_name=(basic.get("shop_title") or "")[:128],
                category=category[:64],
                kind="deal",
                source="taobao",
                affiliate_url=url[:1024],
                commission_rate=_to_float(publish.get("income_rate")),
                coupon_start=coupon_start,
                coupon_end=coupon_end,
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
