"""Database repository: all async DB operations."""
from __future__ import annotations

from typing import Any, Optional
import aiosqlite

from ..config import config


async def _get_db() -> aiosqlite.Connection:
    db = await aiosqlite.connect(config.DB_PATH)
    db.row_factory = aiosqlite.Row
    return db


# ---------------------------------------------------------------------------
# Users
# ---------------------------------------------------------------------------

async def upsert_user(telegram_id: int, username: Optional[str]) -> None:
    async with aiosqlite.connect(config.DB_PATH) as db:
        await db.execute(
            """
            INSERT INTO users (telegram_id, username)
            VALUES (?, ?)
            ON CONFLICT(telegram_id) DO UPDATE SET username = excluded.username
            """,
            (telegram_id, username),
        )
        await db.commit()


# ---------------------------------------------------------------------------
# Monitors
# ---------------------------------------------------------------------------

async def create_monitor(
    user_id: int,
    departure_station: str,
    arrival_station: str,
    target_date: str,
    time_from: str,
    time_to: str,
    train_type: str = "ALL",
    seat_class: str = "ALL",
) -> int:
    async with aiosqlite.connect(config.DB_PATH) as db:
        cursor = await db.execute(
            """
            INSERT INTO monitors
                (user_id, departure_station, arrival_station, target_date,
                 time_from, time_to, train_type, seat_class)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (user_id, departure_station, arrival_station, target_date,
             time_from, time_to, train_type, seat_class),
        )
        await db.commit()
        return cursor.lastrowid  # type: ignore[return-value]


async def get_active_monitors(user_id: Optional[int] = None) -> list[dict[str, Any]]:
    async with aiosqlite.connect(config.DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        if user_id is not None:
            cursor = await db.execute(
                "SELECT * FROM monitors WHERE is_active = TRUE AND user_id = ?",
                (user_id,),
            )
        else:
            cursor = await db.execute(
                "SELECT * FROM monitors WHERE is_active = TRUE"
            )
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]


async def deactivate_monitor(monitor_id: int, user_id: int) -> bool:
    async with aiosqlite.connect(config.DB_PATH) as db:
        cursor = await db.execute(
            "UPDATE monitors SET is_active = FALSE WHERE id = ? AND user_id = ?",
            (monitor_id, user_id),
        )
        await db.commit()
        return cursor.rowcount > 0


async def deactivate_all_user_monitors(user_id: int) -> int:
    async with aiosqlite.connect(config.DB_PATH) as db:
        cursor = await db.execute(
            "UPDATE monitors SET is_active = FALSE WHERE user_id = ? AND is_active = TRUE",
            (user_id,),
        )
        await db.commit()
        return cursor.rowcount


# ---------------------------------------------------------------------------
# Favorites
# ---------------------------------------------------------------------------

async def create_favorite(
    user_id: int,
    day_of_week: Optional[str],
    departure_time: str,
    departure_station: str,
    arrival_station: str,
    label: Optional[str],
) -> int:
    async with aiosqlite.connect(config.DB_PATH) as db:
        cursor = await db.execute(
            """
            INSERT INTO favorites
                (user_id, day_of_week, departure_time, departure_station,
                 arrival_station, label)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (user_id, day_of_week, departure_time, departure_station,
             arrival_station, label),
        )
        await db.commit()
        return cursor.lastrowid  # type: ignore[return-value]


async def get_favorites(user_id: int) -> list[dict[str, Any]]:
    async with aiosqlite.connect(config.DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM favorites WHERE user_id = ? ORDER BY id",
            (user_id,),
        )
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]


async def delete_favorite(favorite_id: int, user_id: int) -> bool:
    async with aiosqlite.connect(config.DB_PATH) as db:
        cursor = await db.execute(
            "DELETE FROM favorites WHERE id = ? AND user_id = ?",
            (favorite_id, user_id),
        )
        await db.commit()
        return cursor.rowcount > 0


# ---------------------------------------------------------------------------
# Reminders
# ---------------------------------------------------------------------------

async def create_reminder(
    user_id: int,
    train_date: str,
    train_time: str,
    minutes_before: int = 30,
) -> int:
    async with aiosqlite.connect(config.DB_PATH) as db:
        cursor = await db.execute(
            """
            INSERT INTO reminders (user_id, train_date, train_time, minutes_before)
            VALUES (?, ?, ?, ?)
            """,
            (user_id, train_date, train_time, minutes_before),
        )
        await db.commit()
        return cursor.lastrowid  # type: ignore[return-value]


async def get_pending_reminders() -> list[dict[str, Any]]:
    async with aiosqlite.connect(config.DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM reminders WHERE notified = FALSE"
        )
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]


async def mark_reminder_notified(reminder_id: int) -> None:
    async with aiosqlite.connect(config.DB_PATH) as db:
        await db.execute(
            "UPDATE reminders SET notified = TRUE WHERE id = ?",
            (reminder_id,),
        )
        await db.commit()


# ---------------------------------------------------------------------------
# Trip History
# ---------------------------------------------------------------------------

async def add_trip_history(
    user_id: int,
    train_number: str,
    departure_station: str,
    arrival_station: str,
    departure_time: str,
) -> None:
    async with aiosqlite.connect(config.DB_PATH) as db:
        await db.execute(
            """
            INSERT INTO trip_history
                (user_id, train_number, departure_station, arrival_station, departure_time)
            VALUES (?, ?, ?, ?, ?)
            """,
            (user_id, train_number, departure_station, arrival_station, departure_time),
        )
        await db.commit()


async def get_trip_history(user_id: int, limit: int = 10) -> list[dict[str, Any]]:
    async with aiosqlite.connect(config.DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM trip_history WHERE user_id = ? ORDER BY created_at DESC LIMIT ?",
            (user_id, limit),
        )
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]
