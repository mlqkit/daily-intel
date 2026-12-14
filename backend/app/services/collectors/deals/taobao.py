"""淘宝联盟（淘宝客 TOP 接口）适配器。

使用新一代「物料精选升级版」接口 taobao.tbk.dg.material.recommend
（旧版 taobao.tbk.dg.material.optional 已于 2024-01-31 下线）。

需要开放平台 appkey/secret 与推广位 adzone_id（未填 adzone_id 时取 PID 末段）。
物料库 material_id 可在后台配置，默认 3756（好券直播-综合）。
凭证缺失或接口报错会抛出带原因的错误，由上层透传到管理端，不再静默返回空。
"""

import hmac
import json
import logging
from datetime import datetime
from hashlib import sha256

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
UPGRADE_METHOD = "taobao.tbk.dg.material.optional.upgrade"
DEFAULT_MATERIAL_ID = "3756"


def _resolve_adzone_id(cfg: dict) -> str:
    """解析推广位 ID。

    adzone_id 优先取配置；PID 格式为 mm_账户_媒体ID_推广位ID。
    常见误填是把媒体 ID 当成 adzone_id，此时自动改用 PID 末段。
    """
    adzone_id = (cfg.get("taobao_adzone_id") or "").strip()
    pid = (cfg.get("taobao_pid") or "").strip()
    parts = pid.split("_")
    pid_ok = len(parts) == 4 and parts[2].isdigit() and parts[3].isdigit()
    pid_adzone = parts[3] if pid_ok else ""
    pid_site = parts[2] if pid_ok else ""

    if adzone_id:
        if pid_adzone and (not adzone_id.isdigit() or adzone_id == pid_site):
            log.warning("淘宝联盟 adzone_id=%s 不是推广位 ID，改用 PID 末段 %s", adzone_id, pid_adzone)
            return pid_adzone
        return adzone_id
    return pid_adzone


def _sign(params: dict, secret: str) -> str:
    """HMAC-SHA256 签名，与官方 SDK 默认的 sign_method 一致。"""
    raw = "".join(f"{k}{params[k]}" for k in sorted(params))
    return hmac.new(
        secret.encode("utf-8"), raw.encode("utf-8"), sha256
    ).hexdigest().upper()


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


_round_robin_cursor = 0


def _resolve_material_ids(cfg: dict) -> list[str]:
    """物料 ID 可多选；兼容旧的单个 taobao_material_id 配置。"""
    raw = (cfg.get("taobao_material_ids") or "").strip()
    if not raw:
        raw = (cfg.get("taobao_material_id") or "").strip()
    ids = [part.strip() for part in raw.split(",") if part.strip().isdigit()]
    return ids or [DEFAULT_MATERIAL_ID]


def _select_materials(cfg: dict) -> list[str]:
    """all=每次采集全部物料库；round_robin=每次按顺序取一个（进程内游标）。"""
    ids = _resolve_material_ids(cfg)
    mode = (cfg.get("taobao_material_mode") or "all").strip().lower()
    if mode == "round_robin" and len(ids) > 1:
        global _round_robin_cursor
        selected = ids[_round_robin_cursor % len(ids)]
        _round_robin_cursor += 1
        return [selected]
    return ids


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


def _error_text(error: dict) -> str:
    code = error.get("code", "")
    sub_code = error.get("sub_code")
    detail = error.get("sub_msg") or error.get("msg") or "未知错误"
    label = f"{code}/{sub_code}" if sub_code else str(code)
    return f"{label}：{detail}"


def _is_pid_error(error) -> bool:
    """判断是否为推广位/媒体不匹配（15/2 pid不正确）。"""
    if not isinstance(error, dict):
        return False
    detail = str(error.get("sub_msg") or error.get("msg") or "").lower()
    return str(error.get("code")) == "15" and ("pid" in detail or "adzone" in detail)


def _request(method: str, app_key: str, app_secret: str, business: dict) -> dict:
    """按官方 SDK 的方式发起请求：公共参数放 query、业务参数放 body。"""
    public = {
        "method": method,
        "app_key": app_key,
        "format": "json",
        "v": "2.0",
        "timestamp": now().strftime("%Y-%m-%d %H:%M:%S"),
        "sign_method": "hmac-sha256",
        # 关闭 simplify，空结果也保留完整响应节点，便于解析与排查
        "simplify": "false",
    }
    public["sign"] = _sign({**public, **business}, app_secret)

    timeout = get_settings().collect_timeout
    failures: list[str] = []
    for gateway in GATEWAYS:
        host = gateway.split("/")[2]
        try:
            with _client(timeout) as client:
                resp = client.post(gateway, params=public, data=business)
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


def _fetch_material(
    app_key: str, app_secret: str, adzone_id: str, material_id: str
) -> list[DealItem]:
    business = {
        "adzone_id": adzone_id,
        "material_id": material_id,
        "page_no": "1",
        "page_size": "100",
    }

    payload = _request(METHOD, app_key, app_secret, business)
    error = payload.get("error_response")
    used_method = METHOD

    # 物料精选报推广位校验错误时，用同一推广位再试物料搜索升级版：
    # 两个接口都报错 → 推广位/媒体绑定问题；这里能通 → 走降级接口
    if _is_pid_error(error):
        alt = _request(
            UPGRADE_METHOD, app_key, app_secret, {**business, "q": "优惠券"}
        )
        alt_error = alt.get("error_response")
        if not isinstance(alt_error, dict):
            log.info("taobao recommend 报 pid 错误，已切换到 optional.upgrade")
            payload, error, used_method = alt, None, UPGRADE_METHOD
        else:
            raise RuntimeError(
                "淘宝联盟接口错误：recommend "
                + _error_text(error)
                + "；upgrade "
                + _error_text(alt_error)
                + f"（实际传参 adzone_id={adzone_id}，material_id={material_id}）"
            )

    if isinstance(error, dict):
        raise RuntimeError(
            "淘宝联盟接口错误 "
            + _error_text(error)
            + f"（实际传参 adzone_id={adzone_id}，material_id={material_id}）"
        )

    response_key = (
        "tbk_dg_material_optional_upgrade_response"
        if used_method == UPGRADE_METHOD
        else "tbk_dg_material_recommend_response"
    )
    body = payload.get(response_key)
    if not isinstance(body, dict):
        # 兼容返回键名差异；simplify 关闭后仍可能遇到空响应
        body = next(
            (
                value
                for key, value in payload.items()
                if key.endswith("_response") and isinstance(value, dict)
            ),
            None,
        )
    if not isinstance(body, dict):
        others = {k: v for k, v in payload.items() if k != "error_response"}
        if not any(others.values()):
            log.warning("taobao %s 返回空响应，按 0 条处理", used_method)
            return []
        snippet = json.dumps(payload, ensure_ascii=False)[:300]
        raise RuntimeError(
            f"淘宝联盟返回结构异常：缺少 {response_key}（返回：{snippet}）"
        )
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
        if coupon_end is not None and coupon_end < now():
            continue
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
                start_at=coupon_start,
                end_at=coupon_end,
                published_at=now(),
            )
        )
    return out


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

    result: list[DealItem] = []
    seen: set[str] = set()
    for material_id in _select_materials(cfg):
        for item in _fetch_material(app_key, app_secret, adzone_id, material_id):
            if item.external_id in seen:
                continue
            seen.add(item.external_id)
            result.append(item)
    return result


class TaobaoAdapter:
    key = "taobao"
    label = "淘宝联盟"

    def fetch(self, config: dict | None = None) -> list[DealItem]:
        return _fetch(config or {})


adapter = TaobaoAdapter()
