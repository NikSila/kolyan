import asyncio
import logging
import sys

from aiogram import Bot, Dispatcher

from bot_v2.config import settings
from bot_v2.handlers import admin, menu, smm, start, voice, welcome_admin

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    stream=sys.stdout,
)
logger = logging.getLogger(__name__)


async def main() -> None:
    bot = Bot(token=settings.telegram_bot_token)
    dp = Dispatcher()

    # Order matters:
    # 1. start — /start, /help commands
    # 2. menu — all menu: callbacks (inline navigation)
    # 3. smm — smm: callbacks
    # 4. admin — pay_ callbacks (payment confirmations)
    # 5. welcome_admin — sticker/photo/gif/video from admin → set welcome media
    # 6. voice — voice messages from anyone
    #
    # welcome_admin MUST come before voice, because admin media
    # (sticker/photo/gif/video) should be caught first.
    dp.include_router(start.router)
    dp.include_router(menu.router)
    dp.include_router(smm.router)
    dp.include_router(admin.router)
    dp.include_router(welcome_admin.router)
    dp.include_router(voice.router)

    await bot.delete_webhook(drop_pending_updates=True)
    logger.info("Колян V2 на связи!")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
