"""调价提示新鲜度判断：提示里的「下次油价X月Y日24时」已过就视为过期。"""

import re
from datetime import datetime, timedelta

from .timeutil import now

_NOTE_DATE_RE = re.compile(r"(\d{1,2})月(\d{1,2})日")


def note_deadline(note: str, ref: datetime | None = None) -> datetime | None:
    """解析提示中的调价时间，24 时按次日 00:00 计算；取离 ref 最近的一次。"""
    if not note:
        return None
    match = _NOTE_DATE_RE.search(note)
    if not match:
        return None
    month, day = int(match.group(1)), int(match.group(2))
    ref = ref or now()

    candidates: list[datetime] = []
    for year in (ref.year - 1, ref.year, ref.year + 1):
        try:
            candidates.append(datetime(year, month, day) + timedelta(days=1))
        except ValueError:
            continue
    if not candidates:
        return None
    return min(candidates, key=lambda dt: abs((dt - ref).total_seconds()))


def is_note_fresh(note: str, ref: datetime | None = None) -> bool:
    """没有日期时无法判断，保留显示；有日期且已过期则返回 False。"""
    deadline = note_deadline(note, ref)
    if deadline is None:
        return True
    return deadline > (ref or now())
