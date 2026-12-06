from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_serializer


class ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class FlashOut(ORM):
    id: int
    content: str
    tags: str
    source: str
    url: str
    published_at: datetime


class DealOut(ORM):
    id: int
    title: str
    price: float | None
    price_text: str
    mall: str
    category: str
    image: str
    url: str
    summary: str
    source: str
    published_at: datetime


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
