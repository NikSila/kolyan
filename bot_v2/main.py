import asyncio
import logging
import sys

from aiogram import Bot, Dispatcher

from bot_v2.config import settings
from bot_v2.handlers import admin, start, voice

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    stream=sys.stdout,
)
logger = logging.getLogger(__name__)


async def main() -> None:
    bot = Bot(token=settings.telegram_bot_token)
    dp = Dispatcher()

    dp.include_router(start.router)
    dp.include_router(voice.router)
    dp.include_router(admin.router)

    await bot.delete_webhook(drop_pending_updates=True)
    logger.info("Колян V2 на связи!")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
