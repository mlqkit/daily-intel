"""新浪财经外盘/内盘实时行情。"""

from ..http_client import get_text

QUOTE_URL = "https://hq.sinajs.cn/list={symbols}"
REFERER = "https://finance.sina.com.cn"

# symbol -> (显示名, 单位, 是否外盘 hf_ 格式)
SYMBOLS = {
    "hf_XAU": ("伦敦金", "美元/盎司", True),
    "nf_AU0": ("沪金主力", "元/克", False),
    "hf_OIL": ("布伦特原油", "美元/桶", True),
    "hf_CL": ("纽约原油", "美元/桶", True),
}


def _num(v: str) -> float:
    try:
        return float(v)
    except (TypeError, ValueError):
        return 0.0


def _parse_line(line: str) -> tuple[str, list[str]] | None:
    if '="' not in line:
        return None
    head, rest = line.split('="', 1)
    symbol = head.split("hq_str_")[-1].strip()
    body = rest.rsplit('"', 1)[0]
    return symbol, body.split(",")


def _build(symbol: str, parts: list[str]) -> dict | None:
    if symbol not in SYMBOLS:
        return None
    name, unit, is_foreign = SYMBOLS[symbol]

    if is_foreign:
        price = _num(parts[0])
        high = _num(parts[4])
        low = _num(parts[5])
        prev_close = _num(parts[7])
        quote_time = parts[6] if len(parts) > 6 else ""
        date = parts[12] if len(parts) > 12 else ""
    else:
        price = _num(parts[8])
        high = _num(parts[3])
        low = _num(parts[4])
        prev_close = _num(parts[10])
        quote_time = parts[1] if len(parts) > 1 else ""
        date = parts[17] if len(parts) > 17 else ""

    if price <= 0:
        return None
    change = price - prev_close if prev_close else 0.0
    change_pct = (change / prev_close * 100) if prev_close else 0.0
    return {
        "symbol": symbol,
        "name": name,
        "price": round(price, 3),
        "prev_close": round(prev_close, 3),
        "change": round(change, 3),
        "change_pct": round(change_pct, 3),
        "high": round(high, 3),
        "low": round(low, 3),
        "unit": unit,
        "quote_time": f"{date} {quote_time}".strip(),
    }


def fetch_quotes() -> list[dict]:
    text = get_text(QUOTE_URL.format(symbols=",".join(SYMBOLS)), referer=REFERER)
    out: list[dict] = []
    for line in text.splitlines():
        parsed = _parse_line(line)
        if not parsed:
            continue
        symbol, parts = parsed
        item = _build(symbol, parts)
        if item:
            out.append(item)
    return out
