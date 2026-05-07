"""Tests for the Korail client (unit-level, no real network calls)."""
from __future__ import annotations

import pytest
from unittest.mock import MagicMock, AsyncMock, patch

from src.korail.client import _parse_train, _seat_available, KorailClient
from src.korail.parser import TrainInfo

# korail2 codes: '11' = available, '13' = sold out
_AVAIL = "11"
_SOLD_OUT = "13"


def _make_mock_train(
    train_no="101",
    train_name="KTX",
    dep_name="대전",
    arr_name="서울",
    dep_date="20260510",
    dep_time="140000",
    arr_time="151000",
    general_seat=_AVAIL,
    special_seat=_SOLD_OUT,
):
    t = MagicMock()
    t.train_no = train_no
    t.train_name = train_name
    t.dep_name = dep_name
    t.arr_name = arr_name
    t.dep_date = dep_date
    t.dep_time = dep_time
    t.arr_time = arr_time
    t.general_seat = general_seat
    t.special_seat = special_seat
    return t


class TestSeatAvailable:
    def test_code_11_is_true(self):
        assert _seat_available("11") is True

    def test_empty_is_false(self):
        assert _seat_available("") is False

    def test_code_13_is_false(self):
        assert _seat_available("13") is False


class TestParsetrain:
    def test_basic_fields(self):
        mock = _make_mock_train()
        info = _parse_train(mock)
        assert info.train_no == "101"
        assert info.train_name == "KTX"
        assert info.dep_station == "대전"
        assert info.arr_station == "서울"
        assert info.dep_date == "2026-05-10"
        assert info.dep_time == "14:00"
        assert info.arr_time == "15:10"

    def test_has_general_seat_when_available(self):
        mock = _make_mock_train(general_seat=_AVAIL, special_seat=_SOLD_OUT)
        info = _parse_train(mock)
        assert info.has_general_seat is True
        assert info.has_special_seat is False
        assert info.has_seat is True

    def test_no_seats(self):
        mock = _make_mock_train(general_seat=_SOLD_OUT, special_seat=_SOLD_OUT)
        info = _parse_train(mock)
        assert info.has_seat is False

    def test_seat_summary_both_available(self):
        mock = _make_mock_train(general_seat=_AVAIL, special_seat=_AVAIL)
        info = _parse_train(mock)
        assert "특실 ✅" in info.seat_summary
        assert "일반실 ✅" in info.seat_summary


class TestKorailClientFiltering:
    """Test search_available_trains time/seat filtering logic."""

    def _make_train_info(self, dep_time: str, has_general=True, has_special=False) -> TrainInfo:
        return TrainInfo(
            train_no="101",
            train_name="KTX",
            dep_station="대전",
            arr_station="서울",
            dep_time=dep_time,
            arr_time="16:00",
            dep_date="2026-05-10",
            has_general_seat=has_general,
            has_special_seat=has_special,
            general_seat_label="예약가능" if has_general else "매진",
            special_seat_label="예약가능" if has_special else "매진",
        )

    @pytest.mark.asyncio
    async def test_filters_out_of_range(self):
        client = KorailClient()
        trains = [
            self._make_train_info("13:00"),  # before range
            self._make_train_info("15:00"),  # in range
            self._make_train_info("19:00"),  # after range
        ]
        with patch.object(client, "search_trains", new=AsyncMock(return_value=trains)):
            result = await client.search_available_trains(
                "대전", "서울", "2026-05-10", "14:00", "18:00"
            )
        assert len(result) == 1
        assert result[0].dep_time == "15:00"

    @pytest.mark.asyncio
    async def test_seat_class_filter_일반실(self):
        client = KorailClient()
        trains = [
            self._make_train_info("15:00", has_general=True, has_special=False),
            self._make_train_info("16:00", has_general=False, has_special=True),
        ]
        with patch.object(client, "search_trains", new=AsyncMock(return_value=trains)):
            result = await client.search_available_trains(
                "대전", "서울", "2026-05-10", "14:00", "18:00", seat_class="일반실"
            )
        assert len(result) == 1
        assert result[0].dep_time == "15:00"
