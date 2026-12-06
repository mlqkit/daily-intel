import httpx

from ..config import get_settings

_settings = get_settings()

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
)

DEFAULT_HEADERS = {
    "User-Agent": UA,
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
}


def get_text(url: str, referer: str | None = None, encoding: str | None = None) -> str:
    headers = dict(DEFAULT_HEADERS)
    if referer:
        headers["Referer"] = referer
    with httpx.Client(
        timeout=_settings.collect_timeout, headers=headers, follow_redirects=True
    ) as client:
        resp = client.get(url)
        resp.raise_for_status()
        if encoding:
            return resp.content.decode(encoding, errors="ignore")
        return resp.text


def get_json(url: str, referer: str | None = None) -> dict:
    headers = dict(DEFAULT_HEADERS)
    headers["Accept"] = "application/json, text/plain, */*"
    if referer:
        headers["Referer"] = referer
    with httpx.Client(
        timeout=_settings.collect_timeout, headers=headers, follow_redirects=True
    ) as client:
        resp = client.get(url)
        resp.raise_for_status()
        return resp.json()
