"""福利采集适配器的公共结构。

每个适配器把第三方返回归一化成 DealItem，再由 collector 统一落库、去重。
"""

from dataclasses import asdict, dataclass
from datetime import datetime
from typing import Protocol


@dataclass
class DealItem:
    external_id: str
    title: str
    url: str = ""
    image: str = ""
    summary: str = ""
    price: float | None = None
    price_text: str = ""
    original_price: float | None = None
    coupon_amount: float | None = None
    mall: str = ""
    shop_name: str = ""
    category: str = ""
    kind: str = "deal"
    source: str = ""
    affiliate_url: str = ""
    commission_rate: float | None = None
    coupon_start: datetime | None = None
    coupon_end: datetime | None = None
    start_at: datetime | None = None
    end_at: datetime | None = None
    published_at: datetime | None = None

    def to_dict(self) -> dict:
        data = asdict(self)
        if data.get("published_at") is None:
            data["published_at"] = datetime.now()
        return data


class SourceAdapter(Protocol):
    key: str
    label: str

    def fetch(self) -> list[DealItem]:
        ...
