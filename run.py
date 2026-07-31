import asyncio
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

from aiohttp import web
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage

from bot.handlers import admin, order, start
from bot.middlewares.db import DbSessionMiddleware
from config.settings import get_settings
from db.database import init_db
from services.payment_checker import PaymentChecker
from web.webhook import create_web_app


def setup_logging() -> None:
    settings = get_settings()
    log_path = Path(settings.log_file)
    log_path.parent.mkdir(parents=True, exist_ok=True)

    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper(), logging.INFO),
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        handlers=[
            logging.StreamHandler(),
            RotatingFileHandler(log_path, maxBytes=5_000_000, backupCount=3, encoding="utf-8"),
        ],
    )


async def main() -> None:
    setup_logging()
    settings = get_settings()
    logger = logging.getLogger(__name__)

    await init_db()

    bot = Bot(token=settings.bot_token)
    dp = Dispatcher(storage=MemoryStorage())

    dp.message.middleware(DbSessionMiddleware())
    dp.callback_query.middleware(DbSessionMiddleware())

    dp.include_router(start.router)
    dp.include_router(order.router)
    dp.include_router(admin.router)

    checker = PaymentChecker(bot)
    checker_task = asyncio.create_task(checker.start())

    web_app = create_web_app(bot)
    runner = web.AppRunner(web_app)
    await runner.setup()
    site = web.TCPSite(runner, settings.webhook_host, settings.webhook_port)
    await site.start()
    logger.info("Webhook server listening on %s:%s", settings.webhook_host, settings.webhook_port)

    try:
        logger.info("Bot started")
        await dp.start_polling(bot)
    finally:
        checker.stop()
        checker_task.cancel()
        await runner.cleanup()
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
