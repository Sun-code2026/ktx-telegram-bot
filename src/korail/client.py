"""Async Korail API client wrapping the synchronous korail2 library."""
from __future__ import annotations

import asyncio
import logging
from datetime import datetime
from functools import partial
from typing import Optional

from korail2 import Korail, KorailError, NoResultsError
from korail2 import TrainType

from ..config import config
from .parser import TrainInfo

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Seat status helpers
# korail2 Train: general_seat / special_seat == '11' means bookable
# ---------------------------------------------------------------------------
_SEAT_AVAILABLE_CODE = "11"


def _seat_available(code: str) -> bool:
    """Return True when the korail2 seat code indicates bookable seats."""
    return code == _SEAT_AVAILABLE_CODE


def _seat_label(code: str) -> str:
    labels = {
        "11": "예약가능",
        "13": "매진",
        "23": "입석/매진",
        "24": "대기접수가능",
    }
    return labels.get(code, code)


def _parse_train(train) -> TrainInfo:
    """Convert a korail2 Train object into our normalised TrainInfo."""
    dep_dt = train.dep_date  # yyyyMMdd
    dep_date = f"{dep_dt[:4]}-{dep_dt[4:6]}-{dep_dt[6:]}" if dep_dt else ""

    dep_time_raw = train.dep_time  # HHmmss
    arr_time_raw = train.arr_time

    def fmt_time(t: str) -> str:
        return f"{t[:2]}:{t[2:4]}" if t and len(t) >= 4 else t

    # korail2 Train exposes general_seat / special_seat as code strings
    general_code: str = getattr(train, "general_seat", "") or ""
    special_code: str = getattr(train, "special_seat", "") or ""

    return TrainInfo(
        train_no=train.train_no,
        train_name=train.train_name,
        dep_station=train.dep_name,
        arr_station=train.arr_name,
        dep_time=fmt_time(dep_time_raw),
        arr_time=fmt_time(arr_time_raw),
        dep_date=dep_date,
        has_general_seat=_seat_available(general_code),
        has_special_seat=_seat_available(special_code),
        general_seat_label=_seat_label(general_code),
        special_seat_label=_seat_label(special_code),
    )


# ---------------------------------------------------------------------------
# Train type mapping
# ---------------------------------------------------------------------------
_TRAIN_TYPE_MAP = {
    "KTX": TrainType.KTX,
    "SRT": TrainType.KTX,   # korail2 does not cover SRT; fall back to KTX
    "ALL": TrainType.ALL,
}


class KorailClient:
    """Thread-safe async wrapper around the blocking korail2 library."""

    def __init__(self) -> None:
        self._korail: Optional[Korail] = None
        self._lock = asyncio.Lock()

    async def _get_client(self) -> Korail:
        async with self._lock:
            if self._korail is None:
                loop = asyncio.get_running_loop()
                self._korail = await loop.run_in_executor(
                    None,
                    partial(Korail, config.KORAIL_ID, config.KORAIL_PW, auto_login=True),
                )
            return self._korail

    async def _run_sync(self, func, *args, **kwargs):
        """Run a blocking korail2 call in the default thread pool."""
        loop = asyncio.get_running_loop()
        client = await self._get_client()
        bound = partial(func, *args, **kwargs)
        return await loop.run_in_executor(None, bound)

    async def search_trains(
        self,
        departure: str,
        arrival: str,
        date: str,          # "YYYY-MM-DD"
        time_from: str,     # "HH:MM"
        train_type: str = "ALL",
        include_no_seats: bool = True,
    ) -> list[TrainInfo]:
        """
        Search trains from *departure* to *arrival* on *date* starting at
        *time_from*.  Returns a list of TrainInfo objects.
        """
        # korail2 expects yyyyMMdd and HHmmss
        date_fmt = date.replace("-", "")
        time_fmt = time_from.replace(":", "") + "00"

        kt = _TRAIN_TYPE_MAP.get(train_type, TrainType.ALL)

        try:
            client = await self._get_client()
            loop = asyncio.get_running_loop()

            def _search():
                return client.search_train_allday(
                    departure,
                    arrival,
                    date_fmt,
                    time_fmt,
                    train_type=kt,
                    include_no_seats=include_no_seats,
                )

            trains = await loop.run_in_executor(None, _search)
            return [_parse_train(t) for t in trains]

        except NoResultsError:
            return []
        except KorailError as exc:
            logger.error("KorailError during search_trains: %s", exc)
            # Re-login and retry once
            async with self._lock:
                self._korail = None
            try:
                client = await self._get_client()
                loop = asyncio.get_running_loop()

                def _search_retry():
                    return client.search_train_allday(
                        departure,
                        arrival,
                        date_fmt,
                        time_fmt,
                        train_type=kt,
                        include_no_seats=include_no_seats,
                    )

                trains = await loop.run_in_executor(None, _search_retry)
                return [_parse_train(t) for t in trains]
            except (KorailError, NoResultsError):
                return []

    async def search_available_trains(
        self,
        departure: str,
        arrival: str,
        date: str,
        time_from: str,
        time_to: str,
        train_type: str = "ALL",
        seat_class: str = "ALL",
    ) -> list[TrainInfo]:
        """
        Search trains and return only those with available seats within
        the requested time window and seat class.
        """
        trains = await self.search_trains(
            departure, arrival, date, time_from,
            train_type=train_type,
            include_no_seats=True,
        )

        result = []
        for t in trains:
            # Filter by time window
            if t.dep_time > time_to:
                continue
            if t.dep_time < time_from:
                continue

            # Filter by seat class
            if seat_class == "ALL" and t.has_seat:
                result.append(t)
            elif seat_class == "일반실" and t.has_general_seat:
                result.append(t)
            elif seat_class == "특실" and t.has_special_seat:
                result.append(t)

        return result


# Module-level singleton
korail_client = KorailClient()
