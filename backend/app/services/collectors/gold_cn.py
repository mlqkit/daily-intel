"""国内金价：品牌首饰金、银行账户金（含积存金报价）、历史走势。

数据源 api.jijinhao.com（金投网行情），需带 Referer。
实时接口字段：q1 现价 / q2 昨收 / q73 买入价 / q74 卖出价 / q70 涨跌 / q80 涨跌幅
历史接口字段：q1 开 / q2 收 / q3 高 / q4 低
"""

import json
from datetime import datetime

import httpx

from ...config import get_settings
from ...utils.timeutil import TZ

_settings = get_settings()

REALTIME_API = "https://api.jijinhao.com/quoteCenter/realTime.htm?codes={codes}"
HISTORY_API = (
    "https://api.jijinhao.com/quoteCenter/history.htm"
    "?code={code}&style={style}&pageSize={size}&currentPage=1"
)
REFERER = "https://quote.cngold.org/"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
    ),
    "Referer": REFERER,
}

# 品牌首饰金（元/克）。中国黄金(JO_52683)是投资金条价，不可比，不纳入
BRANDS = {
    "JO_42660": "周大福",
    "JO_42657": "老凤祥",
    "JO_42653": "周六福",
    "JO_42625": "周生生",
    "JO_42646": "六福珠宝",
    "JO_42634": "老庙",
    "JO_42632": "金至尊",
    "JO_42638": "菜百",
    "JO_52678": "周大生",
    "JO_52670": "潮宏基",
    "JO_351126": "梦金园",
}

# 四大行账户金（人民币，元/克）。各行取人民币金报价，作为积存金的价格基准。
BANKS = {
    "JO_42760": "工行",
    "JO_283982": "中行",
    "JO_283972": "农行",
    "JO_62286": "建行",
}

# 各行产品名，用于页面展示与手续费说明
BANK_PRODUCTS = {
    "JO_42760": "工行纸黄金",
    "JO_283982": "中行账户金",
    "JO_283972": "农行账户金",
    "JO_62286": "建行积存金(AU9999)",
}

# 建行只给单一价格，没有买卖双向报价，按常见点差推算卖出价
SINGLE_PRICE_SPREAD = {"JO_62286": 1.0}

# 走势用的默认基准品种
TREND_CODE = "JO_283982"

# style: 1=1分 2=5分 3=日 4=周 5=月
STYLE_MINUTE = 2
STYLE_DAY = 3


def _get_json(url: str) -> dict:
    with httpx.Client(timeout=_settings.collect_timeout, headers=HEADERS) as client:
        resp = client.get(url)
        resp.raise_for_status()
        text = resp.text
    start = text.find("{")
    end = text.rfind("}")
    if start < 0 or end < 0:
        return {}
    try:
        data = json.loads(text[start : end + 1])
    except json.JSONDecodeError:
        return {}
    return data if isinstance(data, dict) else {}


def _f(item: dict, key: str, digits: int = 2) -> float:
    try:
        return round(float(item.get(key) or 0), digits)
    except (TypeError, ValueError):
        return 0.0


# 各行费率说明（公开资料，供页面提示，实际以银行 App 为准）
FEE_NOTES = {
    "JO_42760": "工行纸黄金点差约 0.5 元/克，无额外手续费",
    "JO_283982": "中行账户金点差约 0.5 元/克，无额外手续费",
    "JO_283972": "农行账户金点差约 0.5 元/克，无额外手续费",
    "JO_62286": "建行积存金买入按克计费，赎回费以 App 显示为准",
}


def _parse_quote(code: str, name: str, item: dict, kind: str) -> dict | None:
    price = _f(item, "q1") or _f(item, "q2")
    if price <= 0:
        return None

    # q73/q74 是双向报价，高者为客户买入价（银行卖出），低者为客户卖出价（银行买入）。
    # 按数值大小判定，避免不同银行字段顺序不一致导致买卖颠倒。
    a, b = _f(item, "q73"), _f(item, "q74")
    if a > 0 and b > 0:
        buy_price, sell_price = max(a, b), min(a, b)
    elif code in SINGLE_PRICE_SPREAD:
        # 只有单一价：按常见点差推一个卖出价，页面会标注为估算
        buy_price = price
        sell_price = round(price - SINGLE_PRICE_SPREAD[code], 2)
    else:
        buy_price = sell_price = price

    quote_time = ""
    try:
        ts = int(item.get("time") or 0)
        if ts:
            quote_time = datetime.fromtimestamp(ts / 1000, TZ).strftime("%Y-%m-%d %H:%M:%S")
    except (TypeError, ValueError):
        pass

    return {
        "code": code,
        "kind": kind,
        "name": name,
        "price": price,
        "buy": buy_price,
        "sell": sell_price,
        "change": _f(item, "q70"),
        "change_pct": _f(item, "q80"),
        "unit": item.get("unit") or "元/克",
        "quote_time": quote_time,
    }


def fetch_gold_cn() -> dict:
    all_codes = list(BRANDS) + list(BANKS)
    data = _get_json(REALTIME_API.format(codes=",".join(all_codes)))

    jewelry = []
    for code, name in BRANDS.items():
        item = data.get(code)
        if isinstance(item, dict):
            parsed = _parse_quote(code, name, item, "jewelry")
            if parsed:
                jewelry.append(parsed)

    banks = []
    for code, name in BANKS.items():
        item = data.get(code)
        if isinstance(item, dict):
            parsed = _parse_quote(code, name, item, "bank")
            if parsed:
                banks.append(parsed)

    return {"jewelry": jewelry, "banks": banks}


def fetch_history(code: str = TREND_CODE, days: int = 40) -> list[dict]:
    """日线历史，返回按日期升序的开高低收。"""
    data = _get_json(
        HISTORY_API.format(code=code, style=STYLE_DAY, size=max(days, 10))
    )
    rows = data.get("data") or []
    points = []
    for row in rows:
        try:
            ts = int(row.get("time") or 0)
        except (TypeError, ValueError):
            continue
        if not ts:
            continue
        date = datetime.fromtimestamp(ts / 1000, TZ).strftime("%Y-%m-%d")
        open_ = _f(row, "q1")
        close = _f(row, "q2")
        high = _f(row, "q3")
        low = _f(row, "q4")
        if min(open_, close, high, low) <= 0:
            continue
        points.append(
            {
                "date": date,
                "open": open_,
                "high": high,
                "low": low,
                "close": close,
            }
        )
    points.sort(key=lambda p: p["date"])
    return points[-days:]


def fetch_intraday(code: str = TREND_CODE, bars: int = 300) -> list[dict]:
    """5 分钟分时，取最近若干个交易日，用于看盘中波动。"""
    data = _get_json(
        HISTORY_API.format(code=code, style=STYLE_MINUTE, size=bars)
    )
    rows = data.get("data") or []
    points = []
    for row in rows:
        try:
            ts = int(row.get("time") or 0)
        except (TypeError, ValueError):
            continue
        if not ts:
            continue
        dt = datetime.fromtimestamp(ts / 1000, TZ)
        close = _f(row, "q2")
        high = _f(row, "q3")
        low = _f(row, "q4")
        open_ = _f(row, "q1")
        if min(open_, close, high, low) <= 0:
            continue
        points.append(
            {
                "date": dt.strftime("%Y-%m-%d %H:%M"),
                "time": dt.strftime("%H:%M"),
                "day": dt.strftime("%m-%d"),
                "open": open_,
                "high": high,
                "low": low,
                "close": close,
            }
        )
    points.sort(key=lambda p: p["date"])
    return points[-bars:]
