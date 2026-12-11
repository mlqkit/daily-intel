"""值得海淘（zhizhizhi）每日优惠，作为福利的电商优惠来源之一。"""

import re
from datetime import datetime, timedelta
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from ...http_client import get_text
from .base import DealItem

BASE = "https://www.zhizhizhi.com/"
REFERER = "https://www.zhizhizhi.com/"


def _parse_price(text: str) -> float | None:
    m = re.search(r"(\d+(?:\.\d+)?)\s*元", text)
    if m:
        try:
            return float(m.group(1))
        except ValueError:
            return None
    return None


def _parse_published(text: str) -> datetime:
    now = datetime.now()
    text = text.strip()
    m = re.search(r"(\d+)\s*分钟前", text)
    if m:
        return now - timedelta(minutes=int(m.group(1)))
    m = re.search(r"(\d+)\s*小时前", text)
    if m:
        return now - timedelta(hours=int(m.group(1)))
    m = re.search(r"(\d+)\s*天前", text)
    if m:
        return now - timedelta(days=int(m.group(1)))
    return now


def _fetch() -> list[DealItem]:
    html = get_text(BASE, referer=REFERER)
    soup = BeautifulSoup(html, "lxml")
    out: list[DealItem] = []
    for node in soup.select("div.post_item"):
        title_node = node.select_one(".ht3")
        link_node = node.select_one(".title_box a[href]")
        if not title_node or not link_node:
            continue
        title = title_node.get_text(strip=True)
        url = urljoin(BASE, link_node.get("href", ""))
        if not title or not url:
            continue
        ext_id_m = re.search(r"/n/([A-Za-z0-9]+)", url)
        external_id = f"zzz-{ext_id_m.group(1)}" if ext_id_m else f"zzz-{abs(hash(url))}"

        price_node = node.select_one(".dprice")
        price_text = price_node.get_text(strip=True) if price_node else ""

        img_node = node.select_one(".post_item_img img")
        image = img_node.get("src", "") if img_node else ""

        mall = ""
        cat = ""
        tag_links = node.select(".right_align a[rel=tag]")
        if tag_links:
            mall = tag_links[0].get_text(strip=True)
        cats = node.select(".lower .right_align a[rel=tag]")
        if cats:
            cat = cats[0].get_text(strip=True)

        excerpt = node.select_one(".excerpt_text")
        summary = excerpt.get_text(" ", strip=True) if excerpt else ""
        summary = re.sub(r"\s*查看全文\s*$", "", summary).strip()

        date_node = node.select_one(".date")
        published_at = _parse_published(date_node.get_text(strip=True) if date_node else "")

        out.append(
            DealItem(
                external_id=external_id,
                title=title,
                url=url,
                image=image,
                summary=summary[:2000],
                price=_parse_price(price_text),
                price_text=price_text[:120],
                mall=mall[:60],
                category=cat[:60],
                kind="deal",
                source="zhizhizhi",
                published_at=published_at,
            )
        )
    return out


class ZhizhizhiAdapter:
    key = "zhizhizhi"
    label = "值得海淘"

    def fetch(self, config: dict | None = None) -> list[DealItem]:
        return _fetch()


adapter = ZhizhizhiAdapter()
