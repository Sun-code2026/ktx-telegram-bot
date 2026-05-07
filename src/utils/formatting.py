"""Korean date/time helpers."""
from __future__ import annotations

from datetime import datetime
import pytz

KST = pytz.timezone("Asia/Seoul")

DAY_KO = {
    "mon": "월",
    "tue": "화",
    "wed": "수",
    "thu": "목",
    "fri": "금",
    "sat": "토",
    "sun": "일",
}

DAY_EN = {v: k for k, v in DAY_KO.items()}


def now_kst() -> datetime:
    return datetime.now(KST)


def format_date(date_str: str) -> str:
    """'2026-05-10'  → '2026년 5월 10일'"""
    try:
        dt = datetime.strptime(date_str, "%Y-%m-%d")
        return f"{dt.year}년 {dt.month}월 {dt.day}일"
    except ValueError:
        return date_str


def format_time(time_str: str) -> str:
    """'14:30' → '14시 30분'"""
    try:
        h, m = time_str.split(":")
        return f"{int(h)}시 {int(m)}분"
    except ValueError:
        return time_str


def day_ko_to_en(day_ko: str) -> str | None:
    return DAY_EN.get(day_ko)


def day_en_to_ko(day_en: str) -> str:
    return DAY_KO.get(day_en.lower(), day_en)
