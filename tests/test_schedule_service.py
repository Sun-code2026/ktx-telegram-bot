"""Tests for schedule_service."""
from __future__ import annotations

import pytest
from unittest.mock import AsyncMock, patch

from src.services.schedule_service import get_timetable
from src.korail.parser import TrainInfo


def _train(dep_time: str) -> TrainInfo:
    return TrainInfo(
        train_no="101",
        train_name="KTX",
        dep_station="대전",
        arr_station="서울",
        dep_time=dep_time,
        arr_time="16:00",
        dep_date="2026-05-10",
        has_general_seat=True,
        has_special_seat=False,
        general_seat_label="예약가능",
        special_seat_label="매진",
    )


@pytest.mark.asyncio
async def test_get_timetable_delegates_to_client():
    expected = [_train("14:00"), _train("15:00")]
    with patch(
        "src.services.schedule_service.korail_client.search_trains",
        new=AsyncMock(return_value=expected),
    ) as mock_search:
        result = await get_timetable("2026-05-10", "14:00")

    mock_search.assert_awaited_once_with(
        "대전", "서울", "2026-05-10", "14:00",
        train_type="ALL",
        include_no_seats=True,
    )
    assert result == expected


@pytest.mark.asyncio
async def test_get_timetable_empty_results():
    with patch(
        "src.services.schedule_service.korail_client.search_trains",
        new=AsyncMock(return_value=[]),
    ):
        result = await get_timetable("2026-05-10")
    assert result == []
