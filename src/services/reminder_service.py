"""Reminder service: departure notifications."""
from __future__ import annotations

import logging
from datetime import datetime, timedelta

import pytz
from apscheduler.triggers.date import DateTrigger
from telegram import Bot

from ..database import repository as repo
from .monitor_service import get_scheduler
from .notification import reminder_message

logger = logging.getLogger(__name__)
KST = pytz.timezone("Asia/Seoul")


def _reminder_job_id(reminder_id: int) -> str:
    return f"reminder_{reminder_id}"


async def _send_reminder(reminder_id: int, bot: Bot) -> None:
    reminders = await repo.get_pending_reminders()
    for r in reminders:
        if r["id"] == reminder_id:
            msg = reminder_message(r)
            try:
                await bot.send_message(chat_id=r["user_id"], text=msg)
            except Exception as exc:
                logger.error("Reminder %d: send error: %s", reminder_id, exc)
            await repo.mark_reminder_notified(reminder_id)
            return


def schedule_reminder(reminder: dict, bot: Bot) -> None:
    """Schedule a single reminder notification."""
    date_str = reminder["train_date"]   # YYYY-MM-DD
    time_str = reminder["train_time"]   # HH:MM
    minutes_before = reminder.get("minutes_before", 30)

    try:
        dep_dt = KST.localize(
            datetime.strptime(f"{date_str} {time_str}", "%Y-%m-%d %H:%M")
        )
        fire_at = dep_dt - timedelta(minutes=minutes_before)
    except ValueError:
        logger.warning("Could not parse reminder date/time: %s %s", date_str, time_str)
        return

    if fire_at <= datetime.now(KST):
        logger.info("Reminder %d fire time already passed, skipping.", reminder["id"])
        return

    sched = get_scheduler()
    sched.add_job(
        _send_reminder,
        trigger=DateTrigger(run_date=fire_at),
        id=_reminder_job_id(reminder["id"]),
        args=[reminder["id"], bot],
        replace_existing=True,
    )
    logger.info(
        "Reminder %d scheduled at %s (-%d min).",
        reminder["id"], fire_at.strftime("%Y-%m-%d %H:%M"), minutes_before,
    )


async def restore_reminders(bot: Bot) -> int:
    """Re-schedule all unnotified reminders from DB (called on startup)."""
    reminders = await repo.get_pending_reminders()
    count = 0
    for r in reminders:
        schedule_reminder(r, bot)
        count += 1
    logger.info("Restored %d pending reminder(s).", count)
    return count
