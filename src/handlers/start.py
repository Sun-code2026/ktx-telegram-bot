"""Handlers for /start and /도움말."""
from __future__ import annotations

from telegram import Update
from telegram.ext import ContextTypes

from ..database import repository as repo

HELP_TEXT = """
🚄 KTX 알림 봇 명령어 안내

*시간표 조회*
/시간표 `날짜` — 해당 날짜 전체 시간표
/시간표 `날짜` `시간` — 특정 시간 이후 시간표
예) `/시간표 2026-05-10`
예) `/시간표 2026-05-10 14:00`

*좌석 모니터링*
/알림설정 `날짜` `시작-종료` — 좌석 모니터링 시작
/알림목록 — 활성 모니터링 목록
/알림취소 `번호` — 모니터링 취소
예) `/알림설정 2026-05-10 14:00-18:00`

*즐겨찾기*
/즐겨찾기 — 즐겨찾기 목록
/즐겨찾기추가 `요일` `시간` — 즐겨찾기 추가
/즐겨찾기삭제 `번호` — 즐겨찾기 삭제
예) `/즐겨찾기추가 월 14:00`

*리마인더*
/리마인더 `날짜` `시간` — 해당 열차 출발 전 알림 등록
예) `/리마인더 2026-05-10 14:00`

/도움말 — 이 안내 보기
""".strip()


async def start_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    await repo.upsert_user(user.id, user.username)
    await update.message.reply_text(
        f"안녕하세요, {user.first_name}님! 👋\n\n"
        "KTX 알림 봇입니다. 좌석 알림과 시간표 조회를 도와드립니다.\n\n"
        + HELP_TEXT,
        parse_mode="Markdown",
    )


async def help_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(HELP_TEXT, parse_mode="Markdown")
