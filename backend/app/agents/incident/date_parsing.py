"""日期解析與事故日期回填（從 `judge.py` 搬出，內容不變）。

`parse_date` 是最底層：判斷、延誤計算、回填都用它。這個檔不匯入 `judge.py`，只用 `judge_keys.py` 的欄位 key。
"""

import re
from dataclasses import dataclass
from datetime import date, timedelta

from app.agents.incident.judge_keys import ACTUAL_DATE_KEY, PLANNED_DATE_KEY

_DATE = re.compile(r"^\s*(\d{4})[/-](\d{1,2})[/-](\d{1,2})\s*$")


@dataclass(frozen=True)
class DateBackfill:
    date: str
    inferred: bool  # True：沒有原定日期，是用實際起飛日期推定的


def backfilled_date(known: dict[str, str], planned: str | None) -> DateBackfill | None:
    """班機延誤的事故日期缺或不是明確的日期（記的是「不知道」）時，要回填的日期（#451）。

    事故日 ＝ 原定起飛日：旅客說原定起飛時間時給了日期就用它（`planned`）；沒有，就用實際起飛日期。
    已經有明確日期的不覆蓋；兩個都沒有回 None。"""
    if parse_date(known.get(PLANNED_DATE_KEY)) is not None:
        return None
    if parse_date(planned) is not None and planned:
        return DateBackfill(planned, inferred=False)
    actual = parse_date(known.get(ACTUAL_DATE_KEY))
    if actual is not None:
        return DateBackfill(f"{actual:%Y/%m/%d}", inferred=True)
    return None


def backfilled_stated_date(
    known: dict[str, str], said: str | None, start: date | None, end: date | None
) -> DateBackfill | None:
    """就醫、行李等沒有其他日期可推的事故：事故日期缺或「不知道」，旅客這句話明講了日期（#532）。

    `said` 是旅客明講的日期（`explicit_date` 的結果）。要有保險期間、而且日期落在期間內才回填：
    「11/20 前要送件嗎」的 11/20 是期限，不是事故日。已經有明確日期的不覆蓋。"""
    if start is None or end is None:
        return None
    if parse_date(known.get(PLANNED_DATE_KEY)) is not None:
        return None
    stated = parse_date(said)
    if stated is None or not start <= stated <= end:
        return None
    return DateBackfill(f"{stated:%Y/%m/%d}", inferred=False)


def parse_date(value: str | None) -> date | None:
    m = _DATE.match(value or "")
    if not m:
        return None
    try:
        return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None


# 旅客說「隔天凌晨一點」：模型常用今天去算「隔天」，改由程式依事故日期（原定起飛日）換算
_RELATIVE_DAYS = {
    "隔天": 1,
    "隔日": 1,
    "第二天": 1,
    "次日": 1,
    "翌日": 1,
    "後天": 2,
    "當天": 0,
    "當日": 0,
    "同一天": 0,
}

_EXPLICIT_DATE = re.compile(
    r"(?:(\d{4})\s*[/\-年]\s*)?(\d{1,2})\s*[/\-月]\s*(\d{1,2})\s*[日號]?"
)


def pick_year(
    month: int, day: int, year: int, start: date | None, end: date | None
) -> int:
    """沒寫年份的月日用哪一年：配上某一年會落在保險期間內，就用那一年；都不在期間內（或沒有
    保險期間）才用 year（原本的規則）。年份由程式決定，不由 LLM（F3）。"""
    if start and end:
        for y in range(start.year, end.year + 1):
            try:
                if start <= date(y, month, day) <= end:
                    return y
            except ValueError:
                continue
    return year


def explicit_date(
    text: str,
    year: int,
    start: date | None = None,
    end: date | None = None,
) -> str | None:
    """旅客明講的日期（11/12、11月12日、2026/11/12）；剛好一個才算。

    沒寫年份時，年份由 `pick_year` 依保險期間（start、end）決定，都不在期間內才用 year。"""
    found = list(_EXPLICIT_DATE.finditer(text))
    if len(found) != 1:
        return None
    y, mo, d = found[0].groups()
    try:
        chosen = int(y) if y else pick_year(int(mo), int(d), year, start, end)
        return f"{date(chosen, int(mo), int(d)):%Y/%m/%d}"
    except ValueError:
        return None


def align_year(
    value: str, text: str, year: int, start: date | None, end: date | None
) -> str:
    """模型回的日期，如果旅客的話裡有沒寫年份、月日相同的日期，只是年份不同，以程式算的年份為準。"""
    given = parse_date(value)
    if given is None:
        return value
    for m in _EXPLICIT_DATE.finditer(text):
        y, mo, d = m.groups()
        if y is None and (int(mo), int(d)) == (given.month, given.day):
            chosen = pick_year(given.month, given.day, year, start, end)
            return f"{date(chosen, given.month, given.day):%Y/%m/%d}"
    return value


def relative_actual_date(text: str, planned: str | None) -> str | None:
    """「隔天」「當天」這類說法對應的實際起飛日期；沒有這類字眼或不知道原定日期回 None。"""
    base = parse_date(planned)
    offset = next((d for w, d in _RELATIVE_DAYS.items() if w in text), None)
    if base is None or offset is None:
        return None
    return f"{base + timedelta(days=offset):%Y/%m/%d}"
