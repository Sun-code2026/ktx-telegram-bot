"""Schedule service: timetable queries."""
from __future__ import annotations

from typing import Optional
from ..korail.client import korail_client
from ..korail.parser import TrainInfo
from ..config import config


async def get_timetable(
    date: str,
    time_from: str = "00:00",
    departure: Optional[str] = None,
    arrival: Optional[str] = None,
    train_type: str = "ALL",
) -> list[TrainInfo]:
    dep = departure or config.DEFAULT_DEPARTURE
    arr = arrival or config.DEFAULT_ARRIVAL
    return await korail_client.search_trains(
        dep, arr, date, time_from,
        train_type=train_type,
        include_no_seats=True,
    )
