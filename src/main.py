"""Bot entry point."""
from __future__ import annotations

import logging

from telegram import BotCommand
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
)

from .config import config
from .database.models import init_db
from .handlers.start import start_handler, help_handler
from .handlers.schedule import schedule_handler
from .handlers.monitor import (
    monitor_set_handler,
    monitor_list_handler,
    monitor_cancel_handler,
    monitor_cancel_callback,
)
from .handlers.favorites import (
    favorites_list_handler,
    favorites_add_handler,
    favorites_delete_handler,
    favorites_delete_callback,
)
from .handlers.reminder import reminder_handler
from .services.monitor_service import get_scheduler, restore_monitors
from .services.reminder_service import restore_reminders

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


async def post_init(application: Application) -> None:
    """Called by PTB after the application initialises (inside run_polling)."""
    bot = application.bot

    # Initialise database
    await init_db()
    logger.info("Database initialised.")

    # Set bot command menu
    await bot.set_my_commands([
        BotCommand("start", "봇 시작"),
        BotCommand("시간표", "시간표 조회"),
        BotCommand("알림설정", "좌석 모니터링 시작"),
        BotCommand("알림목록", "활성 모니터링 목록"),
        BotCommand("알림취소", "모니터링 취소"),
        BotCommand("즐겨찾기", "즐겨찾기 목록"),
        BotCommand("즐겨찾기추가", "즐겨찾기 추가"),
        BotCommand("즐겨찾기삭제", "즐겨찾기 삭제"),
        BotCommand("리마인더", "출발 전 알림 등록"),
        BotCommand("도움말", "전체 명령어 안내"),
    ])

    # Start the APScheduler
    scheduler = get_scheduler()
    if not scheduler.running:
        scheduler.start()

    # Restore persisted monitors and reminders
    n_monitors = await restore_monitors(bot)
    n_reminders = await restore_reminders(bot)
    logger.info("Startup: restored %d monitors, %d reminders.", n_monitors, n_reminders)


async def post_shutdown(application: Application) -> None:
    scheduler = get_scheduler()
    if scheduler.running:
        scheduler.shutdown(wait=False)


def main() -> None:
    app = (
        Application.builder()
        .token(config.TELEGRAM_BOT_TOKEN)
        .post_init(post_init)
        .post_shutdown(post_shutdown)
        .build()
    )

    # Register command handlers
    app.add_handler(CommandHandler("start", start_handler))
    app.add_handler(CommandHandler("도움말", help_handler))
    app.add_handler(CommandHandler("시간표", schedule_handler))
    app.add_handler(CommandHandler("알림설정", monitor_set_handler))
    app.add_handler(CommandHandler("알림목록", monitor_list_handler))
    app.add_handler(CommandHandler("알림취소", monitor_cancel_handler))
    app.add_handler(CommandHandler("즐겨찾기", favorites_list_handler))
    app.add_handler(CommandHandler("즐겨찾기추가", favorites_add_handler))
    app.add_handler(CommandHandler("즐겨찾기삭제", favorites_delete_handler))
    app.add_handler(CommandHandler("리마인더", reminder_handler))

    # Inline keyboard callbacks
    app.add_handler(CallbackQueryHandler(monitor_cancel_callback, pattern=r"^cancel_monitor:"))
    app.add_handler(CallbackQueryHandler(favorites_delete_callback, pattern=r"^del_fav:"))

    logger.info("Bot starting… (polling)")
    # run_polling() is synchronous in PTB v20 – it manages its own event loop
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
