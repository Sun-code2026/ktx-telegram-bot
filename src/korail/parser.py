"""Parsed train data structures returned by the Korail client."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class TrainInfo:
    """Normalised representation of a single train (departure → arrival)."""

    train_no: str
    train_name: str          # e.g. "KTX", "KTX-산천"
    dep_station: str
    arr_station: str
    dep_time: str            # "HH:MM"
    arr_time: str            # "HH:MM"
    dep_date: str            # "YYYY-MM-DD"
    has_general_seat: bool
    has_special_seat: bool
    general_seat_label: str  # raw label from API
    special_seat_label: str

    @property
    def has_seat(self) -> bool:
        return self.has_general_seat or self.has_special_seat

    @property
    def seat_summary(self) -> str:
        parts = []
        if self.has_special_seat:
            parts.append("특실 ✅")
        elif self.special_seat_label:
            parts.append(f"특실 {self.special_seat_label}")
        if self.has_general_seat:
            parts.append("일반실 ✅")
        elif self.general_seat_label:
            parts.append(f"일반실 {self.general_seat_label}")
        return " | ".join(parts) if parts else "좌석 없음"

    def booking_url(self) -> str:
        return "https://www.letskorail.com/"
