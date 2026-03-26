import asyncio
import logging
import sys

from aiogram import Bot, Dispatcher

from bot.config import settings
from bot.handlers import generate, start

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    stream=sys.stdout,
)
logger = logging.getLogger(__name__)


async def main() -> None:
    settings.tmp_dir.mkdir(parents=True, exist_ok=True)

    bot = Bot(token=settings.telegram_bot_token)
    dp = Dispatcher()

    dp.include_router(start.router)
    dp.include_router(generate.router)

    await bot.delete_webhook(drop_pending_updates=True)
    logger.info("Колян на связи! Бот запущен.")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
