"""Handlers for /즐겨찾기, /즐겨찾기추가, /즐겨찾기삭제."""
from __future__ import annotations

import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes

from ..database import repository as repo
from ..utils.formatting import day_ko_to_en, day_en_to_ko, format_time
from ..config import config

logger = logging.getLogger(__name__)

DAYS_KO = ["월", "화", "수", "목", "금", "토", "일"]
USAGE_ADD = (
    "사용법: /즐겨찾기추가 `요일` `시간`\n"
    "예) `/즐겨찾기추가 월 14:00`\n"
    "요일: 월 화 수 목 금 토 일 (생략 가능)"
)


def _favorites_text(favorites: list[dict]) -> str:
    if not favorites:
        return "저장된 즐겨찾기가 없습니다."
    lines = ["⭐ 즐겨찾기 목록\n"]
    for f in favorites:
        day_str = day_en_to_ko(f["day_of_week"]) + "요일  " if f["day_of_week"] else ""
        label = f"  ({f['label']})" if f.get("label") else ""
        lines.append(
            f"[{f['id']}] {day_str}{f['departure_station']} → {f['arrival_station']}  "
            f"{format_time(f['departure_time'])}{label}"
        )
    return "\n".join(lines)


async def favorites_list_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    await repo.upsert_user(user.id, user.username)
    favorites = await repo.get_favorites(user.id)
    msg = _favorites_text(favorites)

    if favorites:
        keyboard = [
            [InlineKeyboardButton(f"❌ #{f['id']} 삭제", callback_data=f"del_fav:{f['id']}")]
            for f in favorites
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.message.reply_text(msg, reply_markup=reply_markup)
    else:
        await update.message.reply_text(msg)


async def favorites_add_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    args = context.args or []
    user = update.effective_user
    await repo.upsert_user(user.id, user.username)

    if not args:
        await update.message.reply_text(USAGE_ADD, parse_mode="Markdown")
        return

    day_of_week = None
    if args[0] in DAYS_KO:
        day_of_week = day_ko_to_en(args[0])
        time_arg = args[1] if len(args) > 1 else None
    else:
        time_arg = args[0]

    if not time_arg:
        await update.message.reply_text(USAGE_ADD, parse_mode="Markdown")
        return

    try:
        h, m = time_arg.split(":")
        assert 0 <= int(h) <= 23 and 0 <= int(m) <= 59
    except Exception:
        await update.message.reply_text("시간 형식 오류. 예) `14:00`", parse_mode="Markdown")
        return

    label = " ".join(args[2:]) if len(args) > 2 else None

    fav_id = await repo.create_favorite(
        user_id=user.id,
        day_of_week=day_of_week,
        departure_time=time_arg,
        departure_station=config.DEFAULT_DEPARTURE,
        arrival_station=config.DEFAULT_ARRIVAL,
        label=label,
    )

    day_str = (day_ko_to_en(args[0]) and f"{args[0]}요일 ") if (args[0] in DAYS_KO) else ""
    await update.message.reply_text(
        f"⭐ 즐겨찾기 추가! [{fav_id}]\n"
        f"{day_str}{config.DEFAULT_DEPARTURE} → {config.DEFAULT_ARRIVAL}  {format_time(time_arg)}"
    )


async def favorites_delete_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    args = context.args or []
    user = update.effective_user

    if not args:
        await update.message.reply_text("사용법: /즐겨찾기삭제 `번호`", parse_mode="Markdown")
        return

    try:
        fav_id = int(args[0])
    except ValueError:
        await update.message.reply_text("번호는 숫자여야 합니다.")
        return

    success = await repo.delete_favorite(fav_id, user.id)
    if success:
        await update.message.reply_text(f"✅ 즐겨찾기 #{fav_id} 삭제됐습니다.")
    else:
        await update.message.reply_text("해당 즐겨찾기를 찾을 수 없습니다.")


async def favorites_delete_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Inline button: del_fav:<id>"""
    query = update.callback_query
    await query.answer()

    try:
        fav_id = int(query.data.split(":")[1])
    except (IndexError, ValueError):
        return

    user = query.from_user
    success = await repo.delete_favorite(fav_id, user.id)
    if success:
        await query.edit_message_text(f"✅ 즐겨찾기 #{fav_id} 삭제됐습니다.")
    else:
        await query.edit_message_text("해당 즐겨찾기를 찾을 수 없습니다.")
