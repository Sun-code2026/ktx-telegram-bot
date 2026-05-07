"""Monitor service: seat availability polling backed by APScheduler."""
from __future__ import annotations

import asyncio
import logging
from typing import Any

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from telegram import Bot

from ..config import config
from ..database import repository as repo
from ..korail.client import korail_client
from .notification import seat_available_message

logger = logging.getLogger(__name__)

_scheduler: AsyncIOScheduler | None = None


def get_scheduler() -> AsyncIOScheduler:
    global _scheduler
    if _scheduler is None:
        _scheduler = AsyncIOScheduler(timezone="Asia/Seoul")
    return _scheduler


# ---------------------------------------------------------------------------
# Job implementation
# ---------------------------------------------------------------------------

async def _check_monitor(monitor: dict[str, Any], bot: Bot) -> None:
    """Single poll for one monitor entry."""
    monitor_id = monitor["id"]
    user_id = monitor["user_id"]

    try:
        trains = await korail_client.search_available_trains(
            departure=monitor["departure_station"],
            arrival=monitor["arrival_station"],
            date=monitor["target_date"],
            time_from=monitor["time_from"],
            time_to=monitor["time_to"],
            train_type=monitor.get("train_type", "ALL"),
            seat_class=monitor.get("seat_class", "ALL"),
        )
    except Exception as exc:
        logger.warning("Monitor %d: search error: %s", monitor_id, exc)
        return

    if trains:
        msg = seat_available_message(monitor, trains)
        try:
            await bot.send_message(chat_id=user_id, text=msg)
        except Exception as exc:
            logger.error("Monitor %d: failed to notify user %d: %s", monitor_id, user_id, exc)
        # Deactivate monitor after first successful notification
        await repo.deactivate_monitor(monitor_id, user_id)
        # Remove the APScheduler job
        sched = get_scheduler()
        job_id = _job_id(monitor_id)
        if sched.get_job(job_id):
            sched.remove_job(job_id)
        logger.info("Monitor %d: seats found, monitor deactivated.", monitor_id)


def _job_id(monitor_id: int) -> str:
    return f"monitor_{monitor_id}"


async def _poll_wrapper(monitor_id: int, bot: Bot) -> None:
    """Wrapper that re-fetches the monitor from DB before each poll."""
    monitors = await repo.get_active_monitors()
    for m in monitors:
        if m["id"] == monitor_id:
            await _check_monitor(m, bot)
            return
    # Monitor no longer active – remove job
    sched = get_scheduler()
    job_id = _job_id(monitor_id)
    if sched.get_job(job_id):
        sched.remove_job(job_id)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def schedule_monitor(monitor_id: int, bot: Bot) -> None:
    """Add an APScheduler job for *monitor_id*."""
    sched = get_scheduler()
    interval = max(config.MONITOR_INTERVAL_SECONDS, config.MIN_MONITOR_INTERVAL)
    sched.add_job(
        _poll_wrapper,
        trigger=IntervalTrigger(seconds=interval),
        id=_job_id(monitor_id),
        args=[monitor_id, bot],
        replace_existing=True,
        misfire_grace_time=60,
    )
    logger.info("Monitor %d scheduled (interval=%ds).", monitor_id, interval)


def unschedule_monitor(monitor_id: int) -> None:
    sched = get_scheduler()
    job_id = _job_id(monitor_id)
    if sched.get_job(job_id):
        sched.remove_job(job_id)
        logger.info("Monitor %d unscheduled.", monitor_id)


async def restore_monitors(bot: Bot) -> int:
    """Re-schedule all active monitors from DB (called on startup)."""
    monitors = await repo.get_active_monitors()
    for m in monitors:
        schedule_monitor(m["id"], bot)
    logger.info("Restored %d active monitor(s).", len(monitors))
    return len(monitors)
