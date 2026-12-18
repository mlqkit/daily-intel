"""福利源运行期配置：优先读 app_setting 表，缺省回落到 .env。"""

from sqlalchemy.orm import Session

from ..config import get_settings
from ..models import AppSetting

DEAL_KEYS = [
    "deals_sources",
    "deals_interval_minutes",
    "deals_retention_days",
    "click_retention_days",
    "taobao_app_key",
    "taobao_app_secret",
    "taobao_pid",
    "taobao_adzone_id",
    "taobao_material_id",
    "taobao_material_ids",
    "taobao_material_mode",
    "pdd_client_id",
    "pdd_client_secret",
    "pdd_pid",
]

SECRET_KEYS = {"taobao_app_secret", "pdd_client_secret"}


def _env_defaults() -> dict:
    s = get_settings()
    return {
        "deals_sources": s.deals_sources,
        "deals_interval_minutes": s.deals_interval_minutes,
        "deals_retention_days": s.deals_retention_days,
        "click_retention_days": s.click_retention_days,
        "taobao_app_key": s.tbk_app_key,
        "taobao_app_secret": s.tbk_app_secret,
        "taobao_pid": s.tbk_pid,
        "taobao_adzone_id": s.tbk_adzone_id,
        "taobao_material_id": s.tbk_material_id,
        "taobao_material_ids": s.tbk_material_ids,
        "taobao_material_mode": s.tbk_material_mode,
        "pdd_client_id": s.pdd_client_id,
        "pdd_client_secret": s.pdd_client_secret,
        "pdd_pid": s.pdd_pid,
    }


def load_deal_config(db: Session) -> dict:
    data = _env_defaults()
    rows = db.query(AppSetting).filter(AppSetting.key.in_(DEAL_KEYS)).all()
    for row in rows:
        if row.value:
            data[row.key] = row.value
    return data


def save_deal_config(db: Session, data: dict) -> None:
    """保存配置；密钥类字段传空字符串表示“保持原值不变”。"""
    for key in DEAL_KEYS:
        if key not in data:
            continue
        value = data[key]
        if key in SECRET_KEYS and (value is None or value == ""):
            continue
        row = db.get(AppSetting, key)
        if row is None:
            db.add(AppSetting(key=key, value=str(value or "")))
        else:
            row.value = str(value or "")
    db.commit()


def masked_deal_config(cfg: dict) -> dict:
    """返回给管理端配置页：包含密钥原值（前端默认密码框掩码展示，可切换查看），
    并附带 *_set 标记已配置状态。"""
    out = {k: cfg.get(k, "") for k in DEAL_KEYS}
    for key in SECRET_KEYS:
        out[f"{key}_set"] = bool(cfg.get(key))
    return out
