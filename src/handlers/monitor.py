"""Handlers for /알림설정, /알림목록, /알림취소."""
from __future__ import annotations

import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, CallbackQueryHandler

from ..config import config
from ..database import repository as repo
from ..services import monitor_service
from ..services.notification import monitor_list_message
from ..utils.formatting import format_date

logger = logging.getLogger(__name__)

USAGE_SET = (
    "사용법:\n"
    "/알림설정 `날짜` `시작시간-종료시간`\n"
    "예) `/알림설정 2026-05-10 14:00-18:00`"
)


async def monitor_set_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    args = context.args or []
    user = update.effective_user
    await repo.upsert_user(user.id, user.username)

    if len(args) < 2:
        await update.message.reply_text(USAGE_SET, parse_mode="Markdown")
        return

    date = args[0]
    time_range = args[1]

    # Validate date
    try:
        if len(date) != 10 or date[4] != "-" or date[7] != "-":
            raise ValueError
    except ValueError:
        await update.message.reply_text("날짜 형식 오류. 예) `2026-05-10`", parse_mode="Markdown")
        return

    # Parse time range "HH:MM-HH:MM"
    try:
        time_from, time_to = time_range.split("-")
        # Quick sanity check
        for t in (time_from, time_to):
            h, m = t.split(":")
            assert 0 <= int(h) <= 23 and 0 <= int(m) <= 59
    except Exception:
        await update.message.reply_text(
            "시간 범위 형식 오류. 예) `14:00-18:00`", parse_mode="Markdown"
        )
        return

    # Check monitor limit
    active = await repo.get_active_monitors(user.id)
    if len(active) >= config.MAX_MONITORS_PER_USER:
        await update.message.reply_text(
            f"모니터링은 최대 {config.MAX_MONITORS_PER_USER}개까지 설정할 수 있습니다.\n"
            "/알림취소 로 기존 모니터링을 먼저 취소해주세요."
        )
        return

    monitor_id = await repo.create_monitor(
        user_id=user.id,
        departure_station=config.DEFAULT_DEPARTURE,
        arrival_station=config.DEFAULT_ARRIVAL,
        target_date=date,
        time_from=time_from,
        time_to=time_to,
    )

    bot = context.bot
    monitor_service.schedule_monitor(monitor_id, bot)

    date_str = format_date(date)
    await update.message.reply_text(
        f"✅ 모니터링 시작!\n\n"
        f"📅 {date_str}\n"
        f"🕐 {time_from} ~ {time_to}\n"
        f"🚉 {config.DEFAULT_DEPARTURE} → {config.DEFAULT_ARRIVAL}\n\n"
        f"좌석이 생기면 즉시 알려드립니다! (모니터링 번호: {monitor_id})"
    )


async def monitor_list_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    monitors = await repo.get_active_monitors(user.id)
    msg = monitor_list_message(monitors)

    if monitors:
        keyboard = [
            [InlineKeyboardButton(f"❌ #{m['id']} 취소", callback_data=f"cancel_monitor:{m['id']}")]
            for m in monitors
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.message.reply_text(msg, reply_markup=reply_markup)
    else:
        await update.message.reply_text(msg)


async def monitor_cancel_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    args = context.args or []
    user = update.effective_user

    if not args:
        await update.message.reply_text("사용법: /알림취소 `번호`\n예) `/알림취소 1`", parse_mode="Markdown")
        return

    try:
        monitor_id = int(args[0])
    except ValueError:
        await update.message.reply_text("번호는 숫자여야 합니다.")
        return

    success = await repo.deactivate_monitor(monitor_id, user.id)
    if success:
        monitor_service.unschedule_monitor(monitor_id)
        await update.message.reply_text(f"✅ 모니터링 #{monitor_id} 취소됐습니다.")
    else:
        await update.message.reply_text("해당 모니터링을 찾을 수 없습니다.")


async def monitor_cancel_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Inline button: cancel_monitor:<id>"""
    query = update.callback_query
    await query.answer()

    try:
        monitor_id = int(query.data.split(":")[1])
    except (IndexError, ValueError):
        return

    user = query.from_user
    success = await repo.deactivate_monitor(monitor_id, user.id)
    if success:
        monitor_service.unschedule_monitor(monitor_id)
        await query.edit_message_text(f"✅ 모니터링 #{monitor_id} 취소됐습니다.")
    else:
        await query.edit_message_text("해당 모니터링을 찾을 수 없습니다.")
