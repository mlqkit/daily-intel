"""RSS 采集：按 rss_source 表里启用的源抓取，feedparser 同时支持 RSS/Atom。"""

import hashlib
import re
from datetime import datetime

import feedparser
import httpx

from ...config import get_settings
from ...utils.timeutil import from_timestamp, now

_settings = get_settings()

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
)

TAG_RE = re.compile(r"<[^>]+>")
SPACE_RE = re.compile(r"\s+")


def _strip_html(html: str, limit: int = 600) -> str:
    text = TAG_RE.sub(" ", html or "")
    text = (
        text.replace("&nbsp;", " ")
        .replace("&amp;", "&")
        .replace("&lt;", "<")
        .replace("&gt;", ">")
        .replace("&quot;", '"')
        .replace("&#39;", "'")
    )
    text = SPACE_RE.sub(" ", text).strip()
    return text[:limit]


def _published(entry) -> datetime:
    for key in ("published_parsed", "updated_parsed", "created_parsed"):
        value = entry.get(key)
        if value:
            try:
                import calendar

                ts = calendar.timegm(value)
                return from_timestamp(ts)
            except Exception:
                continue
    return now()


def _guid(entry, source_id: int) -> str:
    raw = entry.get("id") or entry.get("link") or entry.get("title") or ""
    return f"rss-{source_id}-{hashlib.sha1(raw.encode('utf-8')).hexdigest()[:24]}"


def fetch_source(source) -> list[dict]:
    with httpx.Client(
        timeout=_settings.collect_timeout,
        headers={"User-Agent": UA, "Accept": "application/rss+xml, application/xml, text/xml, */*"},
        follow_redirects=True,
    ) as client:
        resp = client.get(source.url)
        resp.raise_for_status()
        parsed = feedparser.parse(resp.content)

    if parsed.get("bozo") and not parsed.get("entries"):
        raise ValueError("RSS 解析失败，内容可能不是有效 feed")

    feed_title = (parsed.get("feed", {}) or {}).get("title", "")
    items: list[dict] = []
    for entry in parsed.get("entries", [])[: source.max_items]:
        title = SPACE_RE.sub(" ", (entry.get("title") or "")).strip()
        if not title:
            continue
        summary_html = entry.get("summary") or entry.get("description") or ""
        if not summary_html and entry.get("content"):
            try:
                summary_html = entry["content"][0].get("value", "")
            except (IndexError, KeyError, TypeError):
                summary_html = ""
        items.append(
            {
                "source_id": source.id,
                "source_name": source.name or feed_title or source.url,
                "guid": _guid(entry, source.id),
                "title": title[:500],
                "link": (entry.get("link") or "")[:500],
                "summary": _strip_html(summary_html),
                "author": (entry.get("author") or "")[:120],
                "category": source.category or "综合",
                "published_at": _published(entry),
            }
        )
    return items
