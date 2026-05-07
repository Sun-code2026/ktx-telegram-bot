"""Handler for /리마인더 command."""
from __future__ import annotations

import logging
from telegram import Update
from telegram.ext import ContextTypes

from ..config import config
from ..database import repository as repo
from ..services import reminder_service
from ..utils.formatting import format_date, format_time

logger = logging.getLogger(__name__)

USAGE = (
    "사용법: /리마인더 `날짜` `시간` [`분전`]\n"
    "예) `/리마인더 2026-05-10 14:00`\n"
    "예) `/리마인더 2026-05-10 14:00 60`  ← 60분 전 알림"
)


async def reminder_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    args = context.args or []
    user = update.effective_user
    await repo.upsert_user(user.id, user.username)

    if len(args) < 2:
        await update.message.reply_text(USAGE, parse_mode="Markdown")
        return

    date = args[0]
    time_str = args[1]
    minutes_before = int(args[2]) if len(args) > 2 else 30

    # Validate
    try:
        if len(date) != 10 or date[4] != "-" or date[7] != "-":
            raise ValueError
        h, m = time_str.split(":")
        assert 0 <= int(h) <= 23 and 0 <= int(m) <= 59
    except Exception:
        await update.message.reply_text(USAGE, parse_mode="Markdown")
        return

    reminder_id = await repo.create_reminder(
        user_id=user.id,
        train_date=date,
        train_time=time_str,
        minutes_before=minutes_before,
    )

    # Fetch and schedule
    pending = await repo.get_pending_reminders()
    for r in pending:
        if r["id"] == reminder_id:
            reminder_service.schedule_reminder(r, context.bot)
            break

    date_str = format_date(date)
    time_fmt = format_time(time_str)
    await update.message.reply_text(
        f"⏰ 리마인더 등록!\n\n"
        f"📅 {date_str}  {time_fmt}\n"
        f"🔔 출발 {minutes_before}분 전에 알림을 보내드립니다."
    )
