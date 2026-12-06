"""新浪外盘日线，用于黄金/原油走势图。"""

import json

from ..http_client import get_text

KLINE_URL = (
    "https://stock2.finance.sina.com.cn/futures/api/jsonp.php/var%20t=/"
    "GlobalFuturesService.getGlobalFuturesDailyKLine?symbol={symbol}&_=2026_12_6"
)
REFERER = "https://finance.sina.com.cn"

# 前端走势图使用的 symbol -> 新浪外盘代码
KLINE_SYMBOLS = {"XAU": "XAU", "OIL": "OIL", "CL": "CL"}


def fetch_kline(symbol: str, limit: int = 180) -> list[dict]:
    code = KLINE_SYMBOLS.get(symbol.upper(), symbol.upper())
    text = get_text(KLINE_URL.format(symbol=code), referer=REFERER)
    start = text.find("[")
    end = text.rfind("]")
    if start < 0 or end < 0:
        return []
    try:
        rows = json.loads(text[start : end + 1])
    except json.JSONDecodeError:
        return []
    points = []
    for row in rows[-limit:]:
        try:
            points.append(
                {
                    "date": row["date"],
                    "open": float(row["open"]),
                    "high": float(row["high"]),
                    "low": float(row["low"]),
                    "close": float(row["close"]),
                }
            )
        except (KeyError, TypeError, ValueError):
            continue
    return points
