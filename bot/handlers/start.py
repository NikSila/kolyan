from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

router = Router()

WELCOME = (
    "Здарова, братан! Я Колян, пацан с Уралмаша. 🤙\n\n"
    "Кидай мне тему — я замучу тебе клип по-пацански:\n"
    "напишу сценарий, накину музон и склею видос.\n\n"
    "Просто напиши, про что хочешь клип, или кинь голосовое — разберусь.\n\n"
    "/help — если чё непонятно"
)

HELP = (
    "Короче, объясняю как тут всё работает:\n\n"
    "1. Ты кидаешь мне тему, типа «сделай клип про пацанов на районе»\n"
    "2. Я пишу сценарий и текст песни\n"
    "3. Генерю музыку и видео\n"
    "4. Собираю всё в клип и отправляю тебе\n\n"
    "Можно текстом, можно голосовым — мне без разницы.\n"
    "Жди пару минут, пока я ваяю шедевр. Го!"
)


@router.message(Command("start"))
async def cmd_start(message: Message) -> None:
    await message.answer(WELCOME)


@router.message(Command("help"))
async def cmd_help(message: Message) -> None:
    await message.answer(HELP)
