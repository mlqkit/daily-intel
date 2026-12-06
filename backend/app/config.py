from functools import lru_cache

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
    geo_cache_hours: int = 24
    collect_timeout: int = 15

    # ---- 管理端 ----
    admin_token: str = "change-me-in-production"
    admin_enabled: bool = True

    # ---- 访问统计 ----
    track_enabled: bool = True
    track_skip_prefixes: str = "/api/admin,/assets,/@vite,/favicon"

    @property
    def server_url(self) -> str:
        return (
            f"mysql+pymysql://{self.db_user}:{self.db_password}"
            f"@{self.db_host}:{self.db_port}/{self.db_name}?charset={self.db_charset}"
        )

    @property
    def server_url_no_db(self) -> str:
        return (
            f"mysql+pymysql://{self.db_user}:{self.db_password}"
            f"@{self.db_host}:{self.db_port}/?charset={self.db_charset}"
        )

    @property
    def skip_prefixes(self) -> list[str]:
        return [p.strip() for p in self.track_skip_prefixes.split(",") if p.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
