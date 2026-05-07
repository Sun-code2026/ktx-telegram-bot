"""Handler for /시간표 command."""
from __future__ import annotations

import logging
from telegram import Update
from telegram.ext import ContextTypes

from ..services.schedule_service import get_timetable
from ..services.notification import schedule_message
from ..config import config

logger = logging.getLogger(__name__)

USAGE = (
    "사용법:\n"
    "/시간표 `날짜` — 예) /시간표 2026-05-10\n"
    "/시간표 `날짜` `시간` — 예) /시간표 2026-05-10 14:00"
)


async def schedule_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    args = context.args or []

    if not args:
        await update.message.reply_text(USAGE, parse_mode="Markdown")
        return

    date = args[0]
    time_from = args[1] if len(args) > 1 else "00:00"

    # Basic validation
    try:
        if len(date) != 10 or date[4] != "-" or date[7] != "-":
            raise ValueError
    except ValueError:
        await update.message.reply_text(
            "날짜 형식이 올바르지 않습니다. 예) `2026-05-10`", parse_mode="Markdown"
        )
        return

    await update.message.reply_text("시간표 조회 중... ⏳")

    try:
        trains = await get_timetable(date, time_from)
    except Exception as exc:
        logger.error("schedule_handler error: %s", exc)
        await update.message.reply_text(
            "코레일 서버 오류가 발생했습니다. 잠시 후 다시 시도해주세요."
        )
        return

    msg = schedule_message(
        trains,
        departure=config.DEFAULT_DEPARTURE,
        arrival=config.DEFAULT_ARRIVAL,
        date=date,
        time_from=time_from if time_from != "00:00" else None,
    )
    await update.message.reply_text(msg)
