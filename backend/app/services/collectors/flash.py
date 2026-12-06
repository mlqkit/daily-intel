"""新浪财经 7x24 快讯。"""

from datetime import datetime

from ..http_client import get_json

FEED_URL = (
    "https://zhibo.sina.com.cn/api/zhibo/feed"
    "?page=1&page_size=40&zhibo_id=152&tag_id=0&dire=f&dpc=1"
)


def _clean(text: str) -> str:
    return (
        text.replace("<br>", "\n")
        .replace("<br/>", "\n")
        .replace("&nbsp;", " ")
        .strip()
    )


def fetch_flashes() -> list[dict]:
    data = get_json(FEED_URL, referer="https://finance.sina.com.cn/7x24/")
    items = data.get("result", {}).get("data", {}).get("feed", {}).get("list", [])
    out: list[dict] = []
    for item in items:
        content = _clean(item.get("rich_text") or "")
        if not content:
            continue
        tags = ",".join(t.get("name", "") for t in item.get("tag", []) if t.get("name"))
        url = ""
        try:
            import json as _json

            ext = _json.loads(item.get("ext") or "{}")
            url = ext.get("docurl", "")
        except Exception:
            pass
        published = item.get("create_time") or ""
        try:
            published_at = datetime.strptime(published, "%Y-%m-%d %H:%M:%S")
        except ValueError:
            published_at = datetime.now()
        out.append(
            {
                "external_id": f"sina-{item.get('id')}",
                "content": content,
                "tags": tags,
                "source": "sina",
                "url": url,
                "published_at": published_at,
            }
        )
    return out
