from datetime import datetime

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Table,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.mysql import LONGTEXT
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base
from .utils.timeutil import now as tz_now


class NewsFlash(Base):
    """7x24 情报快讯。"""

    __tablename__ = "news_flash"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    external_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    content: Mapped[str] = mapped_column(Text)
    tags: Mapped[str] = mapped_column(String(255), default="")
    source: Mapped[str] = mapped_column(String(32), default="sina")
    url: Mapped[str] = mapped_column(String(512), default="")
    published_at: Mapped[datetime] = mapped_column(DateTime, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=tz_now)


class Deal(Base):
    """福利条目：kind=deal 为电商优惠（自动采集），kind=freebie 为白嫖资源（手工录入）。"""

    __tablename__ = "deal"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    external_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    fingerprint: Mapped[str] = mapped_column(String(40), index=True, default="")
    kind: Mapped[str] = mapped_column(String(16), default="deal", index=True)
    title: Mapped[str] = mapped_column(String(512))
    price: Mapped[float | None] = mapped_column(Float, nullable=True)
    price_text: Mapped[str] = mapped_column(String(128), default="")
    original_price: Mapped[float | None] = mapped_column(Float, nullable=True)
    coupon_amount: Mapped[float | None] = mapped_column(Float, nullable=True)
    mall: Mapped[str] = mapped_column(String(64), default="")
    shop_name: Mapped[str] = mapped_column(String(128), default="")
    category: Mapped[str] = mapped_column(String(64), default="")
    category_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    image: Mapped[str] = mapped_column(String(512), default="")
    url: Mapped[str] = mapped_column(String(512), default="")
    affiliate_url: Mapped[str] = mapped_column(String(1024), default="")
    summary: Mapped[str] = mapped_column(LONGTEXT, default="")
    commission_rate: Mapped[float | None] = mapped_column(Float, nullable=True)
    coupon_start: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    coupon_end: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    start_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    end_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    status: Mapped[str] = mapped_column(String(16), default="active", index=True)
    is_manual: Mapped[bool] = mapped_column(Boolean, default=False)
    extra: Mapped[str | None] = mapped_column(LONGTEXT, nullable=True)
    source: Mapped[str] = mapped_column(String(32), default="zhizhizhi")
    published_at: Mapped[datetime] = mapped_column(DateTime, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=tz_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=tz_now, onupdate=tz_now
    )

    tags: Mapped[list["DealTag"]] = relationship(
        secondary="deal_tag_link", lazy="selectin"
    )


deal_tag_link = Table(
    "deal_tag_link",
    Base.metadata,
    Column("deal_id", Integer, ForeignKey("deal.id", ondelete="CASCADE"), primary_key=True),
    Column("tag_id", Integer, ForeignKey("deal_tag.id", ondelete="CASCADE"), primary_key=True),
)


class DealCategory(Base):
    """福利分类，后台可增删改。kind 为空表示两类通用。"""

    __tablename__ = "deal_category"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    kind: Mapped[str] = mapped_column(String(16), default="")
    sort: Mapped[int] = mapped_column(Integer, default=0)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=tz_now)


class DealTag(Base):
    """福利标签，多对多挂到条目上。"""

    __tablename__ = "deal_tag"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    color: Mapped[str] = mapped_column(String(16), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=tz_now)


class AppSetting(Base):
    """运行期配置（键值对），如福利源凭证，后台可改，无需改 .env。"""

    __tablename__ = "app_setting"

    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    value: Mapped[str] = mapped_column(Text, default="")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=tz_now, onupdate=tz_now
    )


class DealClick(Base):
    """福利点击明细：按天 + 平台统计点击次数与去重人数。"""

    __tablename__ = "deal_click"
    __table_args__ = (Index("ix_click_date_platform", "click_date", "platform"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    deal_id: Mapped[int] = mapped_column(Integer, index=True)
    platform: Mapped[str] = mapped_column(String(64), default="")
    source: Mapped[str] = mapped_column(String(32), default="")
    kind: Mapped[str] = mapped_column(String(16), default="")
    device: Mapped[str] = mapped_column(String(16), default="")
    browser: Mapped[str] = mapped_column(String(32), default="")
    os: Mapped[str] = mapped_column(String(32), default="")
    visitor_id: Mapped[str] = mapped_column(String(64), index=True)
    ip: Mapped[str] = mapped_column(String(64), default="")
    referrer: Mapped[str] = mapped_column(String(512), default="")
    click_date: Mapped[str] = mapped_column(String(10), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=tz_now)


class DealOrder(Base):
    """推广订单（多多进宝等），用于后台佣金报表；不保存买家隐私字段。"""

    __tablename__ = "deal_order"
    __table_args__ = (
        UniqueConstraint("platform", "order_id", name="uq_deal_order_platform_id"),
        Index("ix_deal_order_pay_time", "pay_time"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    platform: Mapped[str] = mapped_column(String(16), default="pdd", index=True)
    order_id: Mapped[str] = mapped_column(String(64), index=True)
    pid: Mapped[str] = mapped_column(String(64), default="")
    goods_id: Mapped[str] = mapped_column(String(64), default="")
    goods_name: Mapped[str] = mapped_column(String(512), default="")
    goods_thumb: Mapped[str] = mapped_column(String(512), default="")
    amount: Mapped[float] = mapped_column(Float, default=0)
    commission: Mapped[float] = mapped_column(Float, default=0)
    status: Mapped[int] = mapped_column(Integer, default=0)
    status_text: Mapped[str] = mapped_column(String(32), default="")
    order_time: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    pay_time: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    settle_time: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    update_time: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    synced_at: Mapped[datetime] = mapped_column(DateTime, default=tz_now)


class PricePoint(Base):
    """行情历史（黄金/原油），按 symbol 存日线。"""

    __tablename__ = "price_point"
    __table_args__ = (UniqueConstraint("symbol", "trade_date", name="uq_symbol_date"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    symbol: Mapped[str] = mapped_column(String(32), index=True)
    trade_date: Mapped[str] = mapped_column(String(10), index=True)
    open: Mapped[float] = mapped_column(Float)
    high: Mapped[float] = mapped_column(Float)
    low: Mapped[float] = mapped_column(Float)
    close: Mapped[float] = mapped_column(Float)


class QuoteSnapshot(Base):
    """实时行情快照，每个 symbol 保留最近一条。"""

    __tablename__ = "quote_snapshot"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    symbol: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(64), default="")
    price: Mapped[float] = mapped_column(Float, default=0)
    prev_close: Mapped[float] = mapped_column(Float, default=0)
    change: Mapped[float] = mapped_column(Float, default=0)
    change_pct: Mapped[float] = mapped_column(Float, default=0)
    high: Mapped[float] = mapped_column(Float, default=0)
    low: Mapped[float] = mapped_column(Float, default=0)
    unit: Mapped[str] = mapped_column(String(32), default="")
    quote_time: Mapped[str] = mapped_column(String(32), default="")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=tz_now, onupdate=tz_now
    )


class FuelPrice(Base):
    """分省成品油最高零售价。"""

    __tablename__ = "fuel_price"
    __table_args__ = (UniqueConstraint("province", name="uq_province"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    province: Mapped[str] = mapped_column(String(32), index=True)
    p92: Mapped[float | None] = mapped_column(Float, nullable=True)
    p95: Mapped[float | None] = mapped_column(Float, nullable=True)
    p98: Mapped[float | None] = mapped_column(Float, nullable=True)
    p0: Mapped[float | None] = mapped_column(Float, nullable=True)
    adjust_note: Mapped[str] = mapped_column(String(255), default="")
    source: Mapped[str] = mapped_column(String(32), default="qiyoujiage")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=tz_now, onupdate=tz_now
    )


class GeoCache(Base):
    """IP 归属地缓存，避免反复请求第三方接口。"""

    __tablename__ = "geo_cache"

    ip: Mapped[str] = mapped_column(String(64), primary_key=True)
    country: Mapped[str] = mapped_column(String(64), default="")
    province: Mapped[str] = mapped_column(String(32), default="")
    city: Mapped[str] = mapped_column(String(64), default="")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=tz_now, onupdate=tz_now
    )


class RssSource(Base):
    """可配置的 RSS 源，后台增删改后由定时任务采集。"""

    __tablename__ = "rss_source"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(64))
    url: Mapped[str] = mapped_column(String(512), unique=True)
    category: Mapped[str] = mapped_column(String(32), default="综合")
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    max_items: Mapped[int] = mapped_column(Integer, default=20)
    last_status: Mapped[str] = mapped_column(String(255), default="")
    last_fetched_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    last_count: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=tz_now)


class RssArticle(Base):
    """RSS 抓取到的文章。"""

    __tablename__ = "rss_article"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source_id: Mapped[int] = mapped_column(Integer, index=True)
    source_name: Mapped[str] = mapped_column(String(64), default="")
    guid: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    title: Mapped[str] = mapped_column(String(512))
    link: Mapped[str] = mapped_column(String(512), default="")
    summary: Mapped[str] = mapped_column(LONGTEXT, default="")
    author: Mapped[str] = mapped_column(String(128), default="")
    category: Mapped[str] = mapped_column(String(32), default="")
    published_at: Mapped[datetime] = mapped_column(DateTime, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=tz_now)


class GoldPrice(Base):
    """国内金价：品牌首饰金与银行账户金，按 kind 区分。"""

    __tablename__ = "gold_price"
    __table_args__ = (UniqueConstraint("code", name="uq_gold_code"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(32), index=True)
    kind: Mapped[str] = mapped_column(String(16), index=True)  # jewelry / bank
    name: Mapped[str] = mapped_column(String(64))
    price: Mapped[float] = mapped_column(Float, default=0)
    buy: Mapped[float] = mapped_column(Float, default=0)
    sell: Mapped[float] = mapped_column(Float, default=0)
    change: Mapped[float] = mapped_column(Float, default=0)
    change_pct: Mapped[float] = mapped_column(Float, default=0)
    unit: Mapped[str] = mapped_column(String(32), default="元/克")
    quote_time: Mapped[str] = mapped_column(String(32), default="")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=tz_now, onupdate=tz_now
    )


class GoldPoint(Base):
    """国内金价日线，用于走势图。"""

    __tablename__ = "gold_point"
    __table_args__ = (UniqueConstraint("code", "trade_date", name="uq_gold_code_date"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(32), index=True)
    trade_date: Mapped[str] = mapped_column(String(10), index=True)
    open: Mapped[float] = mapped_column(Float)
    high: Mapped[float] = mapped_column(Float)
    low: Mapped[float] = mapped_column(Float)
    close: Mapped[float] = mapped_column(Float)


class GoldMinute(Base):
    """国内金价 5 分钟分时，用于看盘中波动。"""

    __tablename__ = "gold_minute"
    __table_args__ = (UniqueConstraint("code", "bar_time", name="uq_gold_code_bar"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(32), index=True)
    bar_time: Mapped[str] = mapped_column(String(16), index=True)  # YYYY-MM-DD HH:MM
    open: Mapped[float] = mapped_column(Float)
    high: Mapped[float] = mapped_column(Float)
    low: Mapped[float] = mapped_column(Float)
    close: Mapped[float] = mapped_column(Float)


class PageView(Base):
    """页面访问明细，供管理端统计。"""

    __tablename__ = "page_view"
    __table_args__ = (
        Index("ix_pv_created", "created_at"),
        Index("ix_pv_path_created", "path", "created_at"),
        Index("ix_pv_visitor_created", "visitor_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    path: Mapped[str] = mapped_column(String(255), index=True)
    title: Mapped[str] = mapped_column(String(128), default="")
    referrer: Mapped[str] = mapped_column(String(512), default="")
    visitor_id: Mapped[str] = mapped_column(String(64), index=True)
    session_id: Mapped[str] = mapped_column(String(64), default="")
    ip: Mapped[str] = mapped_column(String(64), default="")
    province: Mapped[str] = mapped_column(String(32), default="")
    country: Mapped[str] = mapped_column(String(32), default="")
    user_agent: Mapped[str] = mapped_column(String(512), default="")
    device: Mapped[str] = mapped_column(String(16), default="desktop")
    browser: Mapped[str] = mapped_column(String(32), default="")
    os: Mapped[str] = mapped_column(String(32), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=tz_now)
