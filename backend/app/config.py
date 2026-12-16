from functools import lru_cache
from urllib.parse import quote_plus

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    # ---- 数据库 ----
    db_host: str = "127.0.0.1"
    db_port: int = 3306
    db_user: str = "root"
    db_password: str = "123456"
    db_name: str = "daily_intel"
    db_charset: str = "utf8mb4"
    db_ssl: bool = False  # TiDB Cloud Serverless 强制 TLS，设为 true

    # ---- 时区：部署在国外服务器也按此时间入库与展示 ----
    tz_name: str = "Asia/Shanghai"

    # ---- 业务 ----
    default_province: str = "北京"
    collect_on_startup: bool = True
    cors_origins: str = "*"
    # ip2region 离线库路径，留空使用内置 app/data/ip2region_v4.xdb
    ip2region_db_path: str = ""
    collect_timeout: int = 15

    # ---- 管理端 ----
    admin_token: str = "change-me-in-production"
    admin_enabled: bool = True

    # ---- 访问统计 ----
    track_enabled: bool = True
    track_skip_prefixes: str = "/api/admin,/assets,/@vite,/favicon"

    # ---- 福利采集源 ----
    # 启用的采集源，逗号分隔：zhizhizhi / taobao / pdd
    deals_sources: str = "zhizhizhi,taobao,pdd"
    # 淘宝联盟开放平台（TOP）
    tbk_app_key: str = ""
    tbk_app_secret: str = ""
    tbk_pid: str = ""
    tbk_adzone_id: str = ""
    # 物料精选升级版物料库 ID，默认 3756（好券直播-综合）
    tbk_material_id: str = ""
    # 可多选，逗号分隔；优先于单个 TBK_MATERIAL_ID
    tbk_material_ids: str = "3756"
    # 拉取方式：all=每次采集全部物料库；round_robin=每次按顺序取一个
    tbk_material_mode: str = "all"
    # 福利源定时采集间隔（分钟），后台可改，保存后立即生效
    deals_interval_minutes: int = 30
    # 数据保留：自动采集的福利 / 点击明细（天），手工录入的福利不删
    deals_retention_days: int = 90
    click_retention_days: int = 180
    # 境外服务器访问国内网关常因 IPv6 黑洞握手超时：默认强制 IPv4（淘宝/拼多多）
    tbk_force_ipv4: bool = True
    # 多多进宝（拼多多联盟）
    pdd_client_id: str = ""
    pdd_client_secret: str = ""
    pdd_pid: str = ""

    @property
    def deals_source_list(self) -> list[str]:
        return [s.strip() for s in self.deals_sources.split(",") if s.strip()]

    @property
    def server_url(self) -> str:
        return (
            f"mysql+pymysql://{quote_plus(self.db_user)}:{quote_plus(self.db_password)}"
            f"@{self.db_host}:{self.db_port}/{self.db_name}?charset={self.db_charset}"
        )

    @property
    def server_url_no_db(self) -> str:
        return (
            f"mysql+pymysql://{quote_plus(self.db_user)}:{quote_plus(self.db_password)}"
            f"@{self.db_host}:{self.db_port}/?charset={self.db_charset}"
        )

    @property
    def skip_prefixes(self) -> list[str]:
        return [p.strip() for p in self.track_skip_prefixes.split(",") if p.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
