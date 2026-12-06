"""汽油价格网：全国分省 92/95/98 号汽油及 0 号柴油最高零售价。"""

import re

from bs4 import BeautifulSoup

from ..http_client import get_text

BASE = "http://www.qiyoujiage.com/"
REFERER = "http://www.qiyoujiage.com/"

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


def fetch_fuel() -> tuple[list[dict], str]:
    html = get_text(BASE, referer=REFERER, encoding="utf-8")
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
