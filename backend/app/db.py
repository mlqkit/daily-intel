import logging

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from .config import get_settings

settings = get_settings()
log = logging.getLogger("db")

# TiDB Cloud Serverless 强制 TLS：DB_SSL=true 时连接走加密（校验证书链，跳过主机名）
CONNECT_ARGS = {"ssl": {"check_hostname": False}} if settings.db_ssl else {}


class Base(DeclarativeBase):
    pass


def ensure_database() -> None:
    """TiDB/MySQL 首次启动时自动建库，避免手动初始化。"""
    engine = create_engine(
        settings.server_url_no_db, pool_pre_ping=True, connect_args=CONNECT_ARGS
    )
    with engine.connect() as conn:
        conn.execute(
            text(
                f"CREATE DATABASE IF NOT EXISTS `{settings.db_name}` "
                f"DEFAULT CHARACTER SET {settings.db_charset} "
                f"COLLATE {settings.db_charset}_general_ci"
            )
        )
        conn.commit()
    engine.dispose()


engine = create_engine(
    settings.server_url,
    pool_pre_ping=True,
    pool_recycle=1800,
    pool_size=10,
    max_overflow=20,
    connect_args=CONNECT_ARGS,
)

SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# 已存在的表补列：create_all 只建新表，不会改旧表结构
COLUMN_PATCHES: dict[str, list[str]] = {
    "deal": [
        "ADD COLUMN fingerprint VARCHAR(40) NOT NULL DEFAULT ''",
        "ADD INDEX ix_deal_fingerprint (fingerprint)",
        "ADD COLUMN kind VARCHAR(16) NOT NULL DEFAULT 'deal'",
        "ADD INDEX ix_deal_kind (kind)",
        "ADD COLUMN category_id INT NULL",
        "ADD INDEX ix_deal_category_id (category_id)",
        "ADD COLUMN shop_name VARCHAR(128) NOT NULL DEFAULT ''",
        "ADD COLUMN original_price FLOAT NULL",
        "ADD COLUMN coupon_amount FLOAT NULL",
        "ADD COLUMN coupon_start DATETIME NULL",
        "ADD COLUMN coupon_end DATETIME NULL",
        "ADD COLUMN start_at DATETIME NULL",
        "ADD COLUMN end_at DATETIME NULL",
        "ADD COLUMN commission_rate FLOAT NULL",
        "ADD COLUMN affiliate_url VARCHAR(1024) NOT NULL DEFAULT ''",
        "ADD COLUMN status VARCHAR(16) NOT NULL DEFAULT 'active'",
        "ADD INDEX ix_deal_status (status)",
        "ADD COLUMN is_manual TINYINT(1) NOT NULL DEFAULT 0",
        "ADD COLUMN extra LONGTEXT NULL",
        "ADD COLUMN updated_at DATETIME NULL",
    ],
    "deal_click": [
        "ADD COLUMN device VARCHAR(16) NOT NULL DEFAULT ''",
        "ADD COLUMN browser VARCHAR(32) NOT NULL DEFAULT ''",
        "ADD COLUMN os VARCHAR(32) NOT NULL DEFAULT ''",
        "ADD COLUMN province VARCHAR(32) NOT NULL DEFAULT ''",
        "ADD INDEX ix_deal_click_province (province)",
        "ADD COLUMN city VARCHAR(32) NOT NULL DEFAULT ''",
    ],
    "gold_price": [
        "ADD COLUMN buy FLOAT NOT NULL DEFAULT 0",
        "ADD COLUMN sell FLOAT NOT NULL DEFAULT 0",
        "ADD COLUMN quote_time VARCHAR(32) NOT NULL DEFAULT ''",
    ],
}


def _migrate_columns() -> None:
    insp = inspect(engine)
    existing_tables = set(insp.get_table_names())
    with engine.connect() as conn:
        for table, statements in COLUMN_PATCHES.items():
            if table not in existing_tables:
                continue
            cols = {c["name"] for c in insp.get_columns(table)}
            indexes = {i["name"] for i in insp.get_indexes(table)}
            for stmt in statements:
                if "ADD COLUMN" in stmt:
                    col = stmt.split("ADD COLUMN", 1)[1].split()[0].strip("`")
                    if col in cols:
                        continue
                elif "ADD INDEX" in stmt:
                    idx = stmt.split("ADD INDEX", 1)[1].split()[0].strip("`")
                    if idx in indexes:
                        continue
                else:
                    continue
                try:
                    conn.execute(text(f"ALTER TABLE `{table}` {stmt}"))
                    conn.commit()
                    log.info("migrated %s: %s", table, stmt)
                except Exception as exc:
                    conn.rollback()
                    log.warning("migrate %s failed (%s): %s", table, stmt, exc)


def init_models() -> None:
    from . import models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    _migrate_columns()
