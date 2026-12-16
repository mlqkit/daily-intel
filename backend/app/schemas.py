from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_serializer, model_validator

from .utils.fuel_note import is_note_fresh


class ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class FlashOut(ORM):
    id: int
    content: str
    tags: str
    source: str
    url: str
    published_at: datetime


class DealTagOut(ORM):
    id: int
    name: str
    color: str = ""


class DealOut(ORM):
    id: int
    kind: str = "deal"
    title: str
    price: float | None
    price_text: str
    original_price: float | None = None
    coupon_amount: float | None = None
    mall: str
    shop_name: str = ""
    category: str
    category_id: int | None = None
    image: str
    url: str
    summary: str
    source: str
    status: str = "active"
    is_manual: bool = False
    coupon_end: datetime | None = None
    end_at: datetime | None = None
    published_at: datetime
    tags: list[DealTagOut] = []


class DealOrderOut(ORM):
    id: int
    platform: str
    order_id: str
    pid: str = ""
    goods_id: str = ""
    goods_name: str = ""
    goods_thumb: str = ""
    amount: float = 0
    commission: float = 0
    status: int = 0
    status_text: str = ""
    order_time: datetime | None = None
    pay_time: datetime | None = None
    settle_time: datetime | None = None
    update_time: datetime | None = None


class DealCreate(BaseModel):
    kind: str = Field(default="freebie", max_length=16)
    title: str = Field(min_length=1, max_length=512)
    url: str = Field(default="", max_length=1024)
    image: str = Field(default="", max_length=512)
    summary: str = ""
    price: float | None = None
    price_text: str = Field(default="", max_length=128)
    original_price: float | None = None
    coupon_amount: float | None = None
    mall: str = Field(default="", max_length=64)
    shop_name: str = Field(default="", max_length=128)
    category_id: int | None = None
    tags: list[str] = []
    end_at: datetime | None = None
    status: str = Field(default="active", max_length=16)
    published_at: datetime | None = None


class DealUpdate(BaseModel):
    kind: str | None = Field(default=None, max_length=16)
    title: str | None = Field(default=None, min_length=1, max_length=512)
    url: str | None = Field(default=None, max_length=1024)
    image: str | None = Field(default=None, max_length=512)
    summary: str | None = None
    price: float | None = None
    price_text: str | None = Field(default=None, max_length=128)
    original_price: float | None = None
    coupon_amount: float | None = None
    mall: str | None = Field(default=None, max_length=64)
    shop_name: str | None = Field(default=None, max_length=128)
    category_id: int | None = None
    tags: list[str] | None = None
    end_at: datetime | None = None
    status: str | None = Field(default=None, max_length=16)


class DealBulkDelete(BaseModel):
    ids: list[int] = Field(min_length=1, max_length=500)


class DealTestIn(BaseModel):
    """测试拉取时可传未保存的凭证；留空则回落到已保存配置。"""

    taobao_app_key: str | None = Field(default=None, max_length=128)
    taobao_app_secret: str | None = Field(default=None, max_length=512)
    taobao_pid: str | None = Field(default=None, max_length=128)
    taobao_adzone_id: str | None = Field(default=None, max_length=128)
    taobao_material_id: str | None = Field(default=None, max_length=32)
    taobao_material_ids: str | None = Field(default=None, max_length=512)
    taobao_material_mode: str | None = Field(default=None, max_length=16)
    pdd_client_id: str | None = Field(default=None, max_length=128)
    pdd_client_secret: str | None = Field(default=None, max_length=256)
    pdd_pid: str | None = Field(default=None, max_length=128)


class DealCategoryOut(ORM):
    id: int
    name: str
    kind: str = ""
    sort: int = 0
    enabled: bool = True


class DealCategoryIn(BaseModel):
    name: str = Field(min_length=1, max_length=32)
    kind: str = Field(default="", max_length=16)
    sort: int = 0
    enabled: bool = True


class DealTagIn(BaseModel):
    name: str = Field(min_length=1, max_length=32)
    color: str = Field(default="", max_length=16)


class DealConfigIn(BaseModel):
    deals_sources: str = Field(default="", max_length=128)
    deals_interval_minutes: int = Field(default=30, ge=5, le=1440)
    deals_retention_days: int = Field(default=90, ge=7, le=3650)
    click_retention_days: int = Field(default=180, ge=30, le=3650)
    taobao_app_key: str = Field(default="", max_length=128)
    taobao_app_secret: str = Field(default="", max_length=256)
    taobao_pid: str = Field(default="", max_length=128)
    taobao_adzone_id: str = Field(default="", max_length=64)
    taobao_material_id: str = Field(default="", max_length=32)
    taobao_material_ids: str = Field(default="", max_length=512)
    taobao_material_mode: str = Field(default="all", max_length=16)
    pdd_client_id: str = Field(default="", max_length=128)
    pdd_client_secret: str = Field(default="", max_length=256)
    pdd_pid: str = Field(default="", max_length=128)


class QuoteOut(ORM):
    symbol: str
    name: str
    price: float
    prev_close: float
    change: float
    change_pct: float
    high: float
    low: float
    unit: str
    quote_time: str
    updated_at: datetime


class GoldPriceOut(ORM):
    code: str
    name: str
    price: float
    buy: float
    sell: float
    change: float
    change_pct: float
    unit: str
    quote_time: str = ""
    updated_at: datetime
    product: str = ""
    fee_note: str = ""
    sell_estimated: bool = False


class GoldCnOut(BaseModel):
    jewelry: list[GoldPriceOut] = []
    banks: list[GoldPriceOut] = []
    jewelry_avg: float = 0
    jewelry_high: float = 0
    jewelry_low: float = 0


class KlinePoint(BaseModel):
    date: str
    open: float
    high: float
    low: float
    close: float


class GoldKlineOut(BaseModel):
    code: str
    points: list[KlinePoint] = []


class KlineOut(BaseModel):
    symbol: str
    points: list[KlinePoint]


class FuelOut(ORM):
    province: str
    p92: float | None
    p95: float | None
    p98: float | None
    p0: float | None
    adjust_note: str
    source: str
    updated_at: datetime

    @model_validator(mode="after")
    def _drop_stale_note(self):
        """调价日期已过的提示不再返回，避免展示过期信息。"""
        if self.adjust_note and not is_note_fresh(self.adjust_note):
            self.adjust_note = ""
        return self


class FuelLocalOut(BaseModel):
    province: str
    city: str = ""
    detected: bool = False
    prices: FuelOut | None = None
    national_avg: dict[str, float] = {}


class RssArticleOut(ORM):
    id: int
    source_id: int
    source_name: str
    title: str
    link: str
    summary: str
    author: str
    category: str
    published_at: datetime


class RssSourceOut(ORM):
    id: int
    name: str
    url: str
    category: str
    enabled: bool
    max_items: int
    last_status: str
    last_fetched_at: datetime | None
    last_count: int


class RssSourceCreate(BaseModel):
    name: str = Field(min_length=1, max_length=64)
    url: str = Field(min_length=4, max_length=512)
    category: str = Field(default="综合", max_length=32)
    enabled: bool = True
    max_items: int = Field(default=20, ge=1, le=100)


class RssSourceUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=64)
    url: str | None = Field(default=None, min_length=4, max_length=512)
    category: str | None = Field(default=None, max_length=32)
    enabled: bool | None = None
    max_items: int | None = Field(default=None, ge=1, le=100)


class Page(BaseModel):
    total: int
    items: list


class HealthOut(BaseModel):
    status: str
    db: str
    counts: dict[str, int]
    timezone: str
    server_time: str
