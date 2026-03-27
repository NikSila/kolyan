import logging

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, Message, WebAppInfo

from bot_v2.config import settings

logger = logging.getLogger(__name__)
router = Router()

WELCOME = (
    "Здарова, братан! Я Колян, пацан с Уралмаша. \n\n"
    "Открывай приложуху — там можно замутить клип, "
    "сгенерить музон, создать персонажей и всё такое.\n\n"
    "Или кинь голосовое — я пойму."
)

WELCOME_NO_APP = (
    "Здарова, братан! Я Колян, пацан с Уралмаша. \n\n"
    "Mini App пока не настроен (нужен HTTPS-домен).\n"
    "Кинь голосовое — расшифрую."
)


def _webapp_url_valid() -> bool:
    url = settings.webapp_url
    return url.startswith("https://") and "localhost" not in url


@router.message(Command("start"))
async def cmd_start(message: Message) -> None:
    if _webapp_url_valid():
        rows: list[list[InlineKeyboardButton]] = [[InlineKeyboardButton(
            text="Открыть приложение",
            web_app=WebAppInfo(url=settings.webapp_url),
        )]]
        if settings.admin_chat_id and message.from_user and message.from_user.id == settings.admin_chat_id:
            rows.append([InlineKeyboardButton(text="Statistics", callback_data="admin_stats")])
        kb = InlineKeyboardMarkup(inline_keyboard=rows)
        await message.answer(WELCOME, reply_markup=kb)
    else:
        logger.warning("WEBAPP_URL=%s is not a valid public HTTPS URL, skipping WebApp button", settings.webapp_url)
        await message.answer(WELCOME_NO_APP)


@router.message(Command("help"))
async def cmd_help(message: Message) -> None:
    await message.answer(
        "Жми кнопку «Открыть приложение» — там всё есть:\n"
        "создание персонажей, сценарии, музыка, видео, клипы.\n\n"
        "Голосовое тоже принимаю — расшифрую и отправлю в приложуху."
    )
