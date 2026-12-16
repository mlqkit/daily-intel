"""分省成品油最高零售价：今日油价网为主，汽油价格网兜底。"""

import logging
import re

from bs4 import BeautifulSoup

from ..http_client import get_text
from ...utils.fuel_note import is_note_fresh

log = logging.getLogger("collector.fuel")

XZSO_BASE = "http://www.xzso.cn/"
QIYOUJIAGE_BASE = "http://www.qiyoujiage.com/"
REFERER = QIYOUJIAGE_BASE

# 页面里的短名 -> 标准省名（用于和 IP 归属地匹配）
ALIASES = {
    "北京": "北京", "上海": "上海", "天津": "天津", "重庆": "重庆",
    "河北": "河北", "山西": "山西", "辽宁": "辽宁", "吉林": "吉林",
    "黑龙江": "黑龙江", "江苏": "江苏", "浙江": "浙江", "安徽": "安徽",
    "福建": "福建", "江西": "江西", "山东": "山东", "河南": "河南",
    "湖北": "湖北", "湖南": "湖南", "广东": "广东", "海南": "海南",
    "四川": "四川", "贵州": "贵州", "云南": "云南", "陕西": "陕西",
    "甘肃": "甘肃", "青海": "青海", "台湾": "台湾", "内蒙古": "内蒙古",
    "广西": "广西", "西藏": "西藏", "宁夏": "宁夏", "新疆": "新疆",
}


def _float(v: str) -> float | None:
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _xzso_note(soup: BeautifulSoup) -> str:
    """从页面提取「下次调整日期」与「涨/跌幅」，拼成新的调价提示。"""
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    text = " ".join(soup.get_text(" ").split())
    m = re.search(
        r"下次调整日期[：:]\s*(\d{4})年(\d{1,2})月(\d{1,2})日24时", text
    )
    if not m:
        # 文字被脚本或特殊排版打散时，退回到通用日期匹配
        m = re.search(r"下次调整日期[：:].{0,20}?(\d{1,2})月(\d{1,2})日24时", text)
        if not m:
            return ""
        md = f"{int(m.group(1))}月{int(m.group(2))}日"
    else:
        md = f"{int(m.group(2))}月{int(m.group(3))}日"

    fm = re.search(r"涨\s*/\s*跌幅[：:]\s*([^，。,\s]+)", text)
    forecast = fm.group(1) if fm else ""
    if forecast and forecast != "待定":
        return f"下次油价{md}24时调整，目前预计{forecast}，请及时关注"
    return f"下次油价{md}24时调整，目前预计调整幅度待定"


def _col(headers: list[str], *keys: str) -> int | None:
    for i, h in enumerate(headers):
        if any(k in h for k in keys):
            return i
    return None


def _parse_xzso(html: str) -> tuple[list[dict], str]:
    soup = BeautifulSoup(html, "lxml")
    adjust_note = _xzso_note(soup)

    table = None
    headers: list[str] = []
    for tb in soup.find_all("table"):
        rows = tb.find_all("tr")
        if not rows:
            continue
        head = [c.get_text(" ", strip=True) for c in rows[0].find_all(["th", "td"])]
        if any("省份" in h or "地区" in h for h in head) and any("92" in h for h in head):
            table = tb
            headers = head
            break
    if table is None:
        return [], adjust_note

    c_prov = _col(headers, "省份", "地区")
    c92 = _col(headers, "92")
    c95 = _col(headers, "95")
    c98 = _col(headers, "98")
    c0 = _col(headers, "0号", "柴油")
    if None in (c_prov, c92, c95, c98, c0):
        c_prov, c92, c95, c98, c0 = 0, 1, 2, 3, 4

    out: list[dict] = []
    for tr in table.find_all("tr")[1:]:
        cells = [c.get_text(" ", strip=True) for c in tr.find_all(["td", "th"])]
        if len(cells) <= max(c_prov, c92, c95, c98, c0):
            continue
        raw_name = cells[c_prov]
        province = ALIASES.get(raw_name, raw_name)
        if province not in ALIASES:
            continue
        p92, p95, p98, p0 = (
            _float(cells[c92]),
            _float(cells[c95]),
            _float(cells[c98]),
            _float(cells[c0]),
        )
        if p92 is None and p95 is None:
            continue
        out.append(
            {
                "province": province,
                "p92": p92,
                "p95": p95,
                "p98": p98,
                "p0": p0,
                "adjust_note": adjust_note[:250],
                "source": "xzso",
            }
        )
    return out, adjust_note


def _fetch_xzso() -> tuple[list[dict], str]:
    html = get_text(XZSO_BASE, referer=XZSO_BASE, encoding="utf-8")
    return _parse_xzso(html)


def _parse_qiyoujiage(html: str) -> tuple[list[dict], str]:
    soup = BeautifulSoup(html, "lxml")

    adjust_note = ""
    note_m = re.search(r"下次油价[\s\S]{0,200}?</div>", html)
    if note_m:
        adjust_note = re.sub(r"<[^>]+>", "", note_m.group(0))
        adjust_note = re.sub(r"document\.writeln\([\s\S]*?\);?", "", adjust_note)
        adjust_note = " ".join(adjust_note.split())[:250]

    out: list[dict] = []
    ul = soup.select_one("ul.ylist")
    if not ul:
        return out, adjust_note

    lis = ul.find_all("li")
    buffer: list[str] = []
    for li in lis:
        classes = li.get("class") or []
        if "h" in classes:
            continue
        if "t" in classes:
            link = li.find("a")
            raw_name = link.get_text(strip=True) if link else ""
            province = ALIASES.get(raw_name, raw_name)
            buffer = [province]
        else:
            buffer.append(li.get_text(strip=True))
            if len(buffer) == 5:
                out.append(
                    {
                        "province": buffer[0],
                        "p92": _float(buffer[1]),
                        "p95": _float(buffer[2]),
                        "p98": _float(buffer[3]),
                        "p0": _float(buffer[4]),
                        "adjust_note": adjust_note[:250],
                        "source": "qiyoujiage",
                    }
                )
                buffer = []
    return out, adjust_note


def _fetch_qiyoujiage() -> tuple[list[dict], str]:
    html = get_text(QIYOUJIAGE_BASE, referer=REFERER, encoding="utf-8")
    return _parse_qiyoujiage(html)


def fetch_fuel() -> tuple[list[dict], str]:
    for provider in (_fetch_xzso, _fetch_qiyoujiage):
        try:
            items, note = provider()
        except Exception:
            log.warning("fuel source %s failed", provider.__name__, exc_info=True)
            continue
        if len(items) < 30:
            log.warning(
                "fuel source %s returned only %s rows", provider.__name__, len(items)
            )
            continue
        # 提示里的调价日期已过（上游停更）时不再展示，避免误导
        if note and not is_note_fresh(note):
            log.warning("drop stale fuel note from %s: %s", provider.__name__, note)
            note = ""
            for item in items:
                item["adjust_note"] = ""
        return items, note
    return [], ""
