"""Telegram message formatting for notifications."""
from __future__ import annotations

from typing import Any
from ..korail.parser import TrainInfo
from ..utils.formatting import format_date, format_time


def train_row(t: TrainInfo, idx: int | None = None) -> str:
    prefix = f"{idx}. " if idx is not None else ""
    seat = t.seat_summary
    return (
        f"{prefix}🚄 {t.train_name} {t.train_no}  "
        f"{t.dep_time} → {t.arr_time}\n"
        f"   {seat}"
    )


def schedule_message(
    trains: list[TrainInfo],
    departure: str,
    arrival: str,
    date: str,
    time_from: str | None = None,
) -> str:
    date_str = format_date(date)
    time_str = f" ({format_time(time_from)} 이후)" if time_from else ""
    header = f"🗓 {date_str}  {departure} → {arrival}{time_str}\n\n"

    if not trains:
        return header + "운행 열차가 없습니다."

    rows = [train_row(t, i + 1) for i, t in enumerate(trains)]
    return header + "\n".join(rows)


def seat_available_message(monitor: dict[str, Any], trains: list[TrainInfo]) -> str:
    date_str = format_date(monitor["target_date"])
    lines = [
        f"🔔 좌석 알림!  {monitor['departure_station']} → {monitor['arrival_station']}",
        f"📅 {date_str}  ({monitor['time_from']} ~ {monitor['time_to']})\n",
    ]
    for t in trains:
        lines.append(train_row(t))
    lines.append(f"\n🔗 예약하기: https://www.letskorail.com/")
    return "\n".join(lines)


def monitor_list_message(monitors: list[dict[str, Any]]) -> str:
    if not monitors:
        return "활성 모니터링이 없습니다."
    lines = ["📋 활성 모니터링 목록\n"]
    for m in monitors:
        date_str = format_date(m["target_date"])
        lines.append(
            f"[{m['id']}] {m['departure_station']} → {m['arrival_station']}\n"
            f"    {date_str}  {m['time_from']} ~ {m['time_to']}"
        )
    return "\n".join(lines)


def reminder_message(reminder: dict[str, Any]) -> str:
    date_str = format_date(reminder["train_date"])
    return (
        f"⏰ 출발 리마인더!\n"
        f"📅 {date_str}  {format_time(reminder['train_time'])} 출발\n"
        f"지금 출발 준비하세요! 🚄"
    )
