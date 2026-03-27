"""Retro 90s design system for Kolyan bot.

All text formatting, keyboard builders, and visual elements
in a consistent пацанский ретро style.
"""

from __future__ import annotations

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo

from bot_v2.config import settings

# Prices are fetched from backend config at import time via env.
# We read them lazily to avoid circular imports.
def _prices() -> dict[str, int]:
    """Return pricing dict. Reads from backend .env via bot config."""
    return {
        "script": settings.price_script,
        "music": settings.price_music,
        "video": settings.price_video,
        "clip": settings.price_clip,
        "character": settings.price_character,
        "bonus": settings.new_user_bonus,
    }

# ─── Visual Constants ────────────────────────────────────────────

LOGO_BIG = (
    "░░░░░░░░░░░░░░░░░░░░░░░░░░░░░\n"
    "░█▀▀░█░█░█▀█░█░░░█░█░█▀█░█▀█░\n"
    "░█▀▀░█▀█░█░█░█░░░█▀█░█▀█░█░█░\n"
    "░▀▀▀░▀░▀░▀▀▀░▀▀▀░▀░▀░▀░▀░▀░▀░\n"
    "░░░░░░░░░░░░░░░░░░░░░░░░░░░░░"
)

LOGO_KOLYAN = (
    "██╗  ██╗ ██████╗ ██╗  ██╗   ██╗██╗  \n"
    "██║ ██╔╝██╔═══██╗██║  ╚██╗ ██╔╝██║  \n"
    "█████╔╝ ██║   ██║██║   ╚████╔╝ ██║  \n"
    "██╔═██╗ ██║   ██║██║    ╚██╔╝  ╚═╝  \n"
    "██║  ██╗╚██████╔╝███████╗██║   ██╗  \n"
    "╚═╝  ╚═╝ ╚═════╝ ╚══════╝╚═╝   ╚═╝  "
)

MINI_LOGO = "▓▒░ КОЛЯН ░▒▓"
BRAND_LINE = "░▒▓█  К О Л Я Н  █▓▒░"

DIVIDER = "━━━━━━━━━━━━━━━━━━━━━━━"
DIVIDER_THIN = "┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄"
DIVIDER_DOTS = "· · · · · · · · · · · · ·"

# Emoji set for consistent retro feel
E_FILM = "📼"
E_MUSIC = "💿"
E_VIDEO = "📹"
E_CLIP = "🎬"
E_CHAR = "🕶"
E_MONEY = "💰"
E_STAR = "⭐"
E_BACK = "◀"
E_FIRE = "🔥"
E_ROCKET = "🚀"
E_GEAR = "⚙"
E_PHONE = "📱"
E_CHART = "📊"
E_MEMO = "📝"
E_LINK = "🔗"
E_CHECK = "✅"
E_CROSS = "❌"
E_CLOCK = "🕐"
E_DIAMOND = "💎"
E_PACKAGE = "📦"
E_MEGAPHONE = "📣"
E_TARGET = "🎯"
E_CALENDAR = "📅"
E_LIGHTNING = "⚡"


# ─── Text Builders ───────────────────────────────────────────────

def header(title: str) -> str:
    """Top-level screen header in retro box style."""
    width = max(len(title) + 4, 25)
    top = "┏" + "━" * width + "┓"
    mid = "┃  " + title + " " * (width - len(title) - 2) + "┃"
    bot = "┗" + "━" * width + "┛"
    return f"<code>{top}\n{mid}\n{bot}</code>"


def sub_header(title: str) -> str:
    return f"<b>{'─' * 2} {title} {'─' * 2}</b>"


def stat_line(icon: str, label: str, value: str | int) -> str:
    return f"  {icon} {label}: <b>{value}</b>"


def menu_item(icon: str, title: str, desc: str = "") -> str:
    if desc:
        return f"{icon} <b>{title}</b>\n     <i>{desc}</i>"
    return f"{icon} <b>{title}</b>"


def quote_block(text: str) -> str:
    lines = text.strip().split("\n")
    quoted = "\n".join(f"  │ {line}" for line in lines)
    return f"<code>{quoted}</code>"


def progress_bar(current: int, total: int, width: int = 12) -> str:
    if total == 0:
        ratio = 0.0
    else:
        ratio = current / total
    filled = int(ratio * width)
    bar = "█" * filled + "░" * (width - filled)
    return f"[{bar}] {int(ratio * 100)}%"


def price_tag(label: str, price: int) -> str:
    return f"  {E_DIAMOND} {label} — <b>{price} руб.</b>"


def retro_welcome(name: str) -> str:
    p = _prices()
    bonus = p["bonus"]
    return (
        f"<code>{LOGO_KOLYAN}</code>\n"
        f"{BRAND_LINE}\n"
        f"\n"
        f"<b>Здарова, {name}!</b>\n"
        f"\n"
        f"Я <b>Колян</b> — пацан с Уралмаша.\n"
        f"У меня тут <b>AI-студия</b>:\n"
        f"\n"
        f"  {E_CLIP}  Клипы на нейросетях\n"
        f"  {E_MUSIC}  Музон с вокалом\n"
        f"  {E_VIDEO}  Видосы по сценарию\n"
        f"  {E_CHAR}  Персонажи с твоим лицом\n"
        f"\n"
        f"<code>┌──────────────────────────────┐\n"
        f"│  Новым пацанам — {bonus} руб.{' ' * max(0, 7 - len(str(bonus)))}│\n"
        f"│         НА СТАРТЕ!           │\n"
        f"└──────────────────────────────┘</code>\n"
        f"\n"
        f"{E_LIGHTNING} <b>Жми кнопки — погнали!</b>"
    )


def retro_about() -> str:
    p = _prices()
    return (
        f"{header('О КОЛЯНЕ')}\n"
        f"\n"
        f"Пацаны, расклад такой:\n"
        f"\n"
        f"{E_CLIP} <b>Клипы</b> — полноценные муз. клипы\n"
        f"    с AI-музыкой и AI-видео\n"
        f"\n"
        f"{E_VIDEO} <b>Видео</b> — генерим сцены\n"
        f"    по сценарию или своему промпту\n"
        f"\n"
        f"{E_MUSIC} <b>Музыка</b> — AI-треки\n"
        f"    с текстом или без\n"
        f"\n"
        f"{E_CHAR} <b>Персонажи</b> — загрузи фото,\n"
        f"    AI запомнит внешность\n"
        f"\n"
        f"{DIVIDER_THIN}\n"
        f"\n"
        f"{sub_header('РАСЦЕНКИ')}\n"
        f"\n"
        f"{price_tag('Сценарий', p['script'])}\n"
        f"{price_tag('Музыка', p['music'])}\n"
        f"{price_tag('Видео (сцена)', p['video'])}\n"
        f"{price_tag('Сборка клипа', p['clip'])}\n"
        f"{price_tag('Персонаж', p['character'])}\n"
        f"\n"
        f"<i>Новым пацанам — {p['bonus']} руб. на старте!</i>"
    )


# ─── Keyboard Builders ───────────────────────────────────────────

def btn(text: str, callback_data: str) -> InlineKeyboardButton:
    return InlineKeyboardButton(text=text, callback_data=callback_data)


def btn_url(text: str, url: str) -> InlineKeyboardButton:
    return InlineKeyboardButton(text=text, url=url)


def btn_webapp(text: str, url: str | None = None) -> InlineKeyboardButton:
    target = url or settings.webapp_url
    return InlineKeyboardButton(text=text, web_app=WebAppInfo(url=target))


def webapp_url_valid() -> bool:
    url = settings.webapp_url
    return url.startswith("https://") and "localhost" not in url


def kb_main_menu(is_admin: bool = False) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = [
        [btn(f"{E_CLIP} Создать клип", "menu:create_clip")],
        [
            btn(f"{E_VIDEO} Видео", "menu:my_videos"),
            btn(f"{E_MUSIC} Музыка", "menu:my_music"),
        ],
        [
            btn(f"{E_CHAR} Персонажи", "menu:characters"),
            btn(f"{E_MEMO} Сценарии", "menu:scripts"),
        ],
        [btn(f"{E_MEGAPHONE} SMM-пакеты", "menu:smm")],
        [
            btn(f"{E_MONEY} Баланс", "menu:balance"),
            btn(f"{E_GEAR} О проекте", "menu:about"),
        ],
    ]

    if webapp_url_valid():
        rows.append([btn_webapp(f"{E_PHONE} Открыть приложение")])

    if is_admin:
        rows.append([btn(f"{E_CHART} Админка", "menu:admin")])

    return InlineKeyboardMarkup(inline_keyboard=rows)


def kb_back(to: str = "menu:main") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [btn(f"{E_BACK} Назад", to)],
    ])


def kb_back_with(extra_rows: list[list[InlineKeyboardButton]], to: str = "menu:main") -> InlineKeyboardMarkup:
    rows = list(extra_rows)
    rows.append([btn(f"{E_BACK} Назад", to)])
    return InlineKeyboardMarkup(inline_keyboard=rows)


# ─── Create Clip Wizard ─────────────────────────────────────────

def kb_create_clip() -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = [
        [btn(f"1️⃣ Сценарий", "menu:scripts"), btn(f"2️⃣ Персонажи", "menu:characters")],
        [btn(f"3️⃣ Музыка", "menu:my_music"), btn(f"4️⃣ Видео", "menu:my_videos")],
        [btn(f"5️⃣ Собрать клип", "menu:my_clips")],
    ]
    if webapp_url_valid():
        rows.append([btn_webapp(f"{E_PHONE} Открыть в приложении")])
    rows.append([btn(f"{E_BACK} Главное меню", "menu:main")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def create_clip_text() -> str:
    return (
        f"{header('СОЗДАНИЕ КЛИПА')}\n"
        f"\n"
        f"Пошаговый план, братан:\n"
        f"\n"
        f"<b>1️⃣ Сценарий</b> — опиши идею,\n"
        f"   AI напишет сцены и текст\n"
        f"\n"
        f"<b>2️⃣ Персонажи</b> — загрузи фотки,\n"
        f"   чтоб герои были как надо\n"
        f"\n"
        f"<b>3️⃣ Музыка</b> — сгенери трек\n"
        f"   из сценария или свой\n"
        f"\n"
        f"<b>4️⃣ Видео</b> — генерим сцены\n"
        f"   по сценарию с персонажами\n"
        f"\n"
        f"<b>5️⃣ Сборка</b> — склеиваем всё\n"
        f"   в готовый клип\n"
        f"\n"
        f"{DIVIDER_DOTS}\n"
        f"<i>Жми на шаг или открой приложение</i>"
    )


# ─── Section Screens ─────────────────────────────────────────────

def scripts_text(count: int = 0) -> str:
    status = f"У тебя <b>{count}</b> сценариев" if count else "Пока нет сценариев"
    return (
        f"{header('СЦЕНАРИИ')}\n"
        f"\n"
        f"{E_MEMO} {status}\n"
        f"\n"
        f"Сценарий — это основа клипа:\n"
        f"сцены, текст песни, промпт для музыки.\n"
        f"\n"
        f"{DIVIDER_DOTS}\n"
        f"<i>Создай в приложении или кинь войс</i>"
    )


def characters_text(count: int = 0) -> str:
    status = f"У тебя <b>{count}</b> персонажей" if count else "Пока нет персонажей"
    return (
        f"{header('ПЕРСОНАЖИ')}\n"
        f"\n"
        f"{E_CHAR} {status}\n"
        f"\n"
        f"Загрузи фото — AI запомнит внешность\n"
        f"и будет рисовать персонажа точно.\n"
        f"\n"
        f"{DIVIDER_DOTS}\n"
        f"<i>Управляй персонажами в приложении</i>"
    )


def videos_text(count: int = 0) -> str:
    status = f"У тебя <b>{count}</b> видео" if count else "Пока нет видео"
    return (
        f"{header('МОИ ВИДЕО')}\n"
        f"\n"
        f"{E_VIDEO} {status}\n"
        f"\n"
        f"Каждая сцена сценария = одно видео.\n"
        f"Генерим через Veo с персонажами.\n"
        f"\n"
        f"{DIVIDER_DOTS}\n"
        f"<i>Генери видео в приложении</i>"
    )


def music_text(count: int = 0) -> str:
    status = f"У тебя <b>{count}</b> треков" if count else "Пока нет треков"
    return (
        f"{header('МОЯ МУЗЫКА')}\n"
        f"\n"
        f"{E_MUSIC} {status}\n"
        f"\n"
        f"AI-треки с вокалом и текстом.\n"
        f"Из сценария или свой промпт.\n"
        f"\n"
        f"{DIVIDER_DOTS}\n"
        f"<i>Генери музыку в приложении</i>"
    )


def clips_text(count: int = 0) -> str:
    status = f"У тебя <b>{count}</b> клипов" if count else "Пока нет клипов"
    return (
        f"{header('МОИ КЛИПЫ')}\n"
        f"\n"
        f"{E_CLIP} {status}\n"
        f"\n"
        f"Клип = видео + музыка.\n"
        f"Собирается из готовых материалов.\n"
        f"\n"
        f"{DIVIDER_DOTS}\n"
        f"<i>Собери клип в приложении</i>"
    )


def balance_text(balance: int = 0) -> str:
    p = _prices()
    return (
        f"{header('БАЛАНС')}\n"
        f"\n"
        f"{E_MONEY} На счету: <b>{balance} руб.</b>\n"
        f"\n"
        f"{sub_header('РАСЦЕНКИ')}\n"
        f"{price_tag('Сценарий', p['script'])}\n"
        f"{price_tag('Персонаж', p['character'])}\n"
        f"{price_tag('Музыка', p['music'])}\n"
        f"{price_tag('Видео (сцена)', p['video'])}\n"
        f"{price_tag('Сборка клипа', p['clip'])}\n"
        f"\n"
        f"{DIVIDER_DOTS}\n"
        f"<i>Пополни через приложение</i>"
    )


# ─── SMM / MindBox ──────────────────────────────────────────────

def kb_smm() -> InlineKeyboardMarkup:
    rows = [
        [btn(f"{E_ROCKET} Быстрый клип для соцсетей", "smm:quick_clip")],
        [btn(f"{E_CALENDAR} Контент-план на неделю", "smm:content_plan")],
        [btn(f"{E_TARGET} Промо-ролик для продукта", "smm:promo")],
        [btn(f"{E_MEGAPHONE} Сторис-пак (5 шт.)", "smm:stories")],
        [btn(f"{E_PACKAGE} Полный SMM-пакет", "smm:full_pack")],
        [btn(f"{E_BACK} Главное меню", "menu:main")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def smm_main_text() -> str:
    return (
        f"{header('SMM-ПАКЕТЫ')}\n"
        f"\n"
        f"{E_MEGAPHONE} <b>Готовые сценарии для бизнеса</b>\n"
        f"\n"
        f"Выбери пакет — получи инструкцию\n"
        f"и создай контент в приложении.\n"
        f"\n"
        f"{DIVIDER_THIN}\n"
        f"\n"
        f"{menu_item(E_ROCKET, 'Быстрый клип', '15-сек видео для Reels/TikTok')}\n"
        f"\n"
        f"{menu_item(E_CALENDAR, 'Контент-план', '7 постов + 3 видео на неделю')}\n"
        f"\n"
        f"{menu_item(E_TARGET, 'Промо-ролик', '30-сек реклама продукта')}\n"
        f"\n"
        f"{menu_item(E_MEGAPHONE, 'Сторис-пак', '5 коротких сторис')}\n"
        f"\n"
        f"{menu_item(E_PACKAGE, 'Полный пакет', 'Клип + сторис + промо')}\n"
    )


def smm_scenario_text(
    title: str,
    description: str,
    steps: list[str],
    cost_estimate: str,
    mindbox_tip: str = "",
) -> str:
    steps_text = "\n".join(f"  <b>{i+1}.</b> {s}" for i, s in enumerate(steps))
    parts = [
        f"{header(title)}",
        f"\n{description}\n",
        f"{sub_header('ПОШАГОВЫЙ ПЛАН')}",
        f"\n{steps_text}\n",
        f"{DIVIDER_DOTS}",
        f"\n{E_MONEY} <b>Примерная стоимость:</b> {cost_estimate}",
    ]
    if mindbox_tip:
        parts.append(f"\n{sub_header('MINDBOX-ИНТЕГРАЦИЯ')}")
        parts.append(f"\n{E_LINK} <i>{mindbox_tip}</i>")
    return "\n".join(parts)


# ─── Admin ───────────────────────────────────────────────────────

def kb_admin() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [btn(f"{E_CHART} Статистика", "admin:stats")],
        [btn(f"{E_BACK} Главное меню", "menu:main")],
    ])


def admin_text() -> str:
    return (
        f"{header('АДМИНКА')}\n"
        f"\n"
        f"{E_GEAR} Управление ботом\n"
    )


def admin_stats_text(data: dict) -> str:
    return (
        f"{header('СТАТИСТИКА')}\n"
        f"\n"
        f"{sub_header('ПОЛЬЗОВАТЕЛИ')}\n"
        f"{stat_line(E_CHAR, 'Всего', data.get('users_count', 0))}\n"
        f"{stat_line(E_MONEY, 'Баланс', str(data.get('total_users_balance', 0)) + ' руб.')}\n"
        f"\n"
        f"{sub_header('КОНТЕНТ')}\n"
        f"{stat_line(E_MEMO, 'Сценарии', data.get('scripts_count', 0))}\n"
        f"{stat_line(E_MUSIC, 'Музыка', data.get('music_count', 0))}\n"
        f"{stat_line(E_VIDEO, 'Видео', data.get('video_count', 0))}\n"
        f"{stat_line(E_CLIP, 'Клипы', data.get('clip_count', 0))}\n"
        f"\n"
        f"{sub_header('ФИНАНСЫ')}\n"
        f"{stat_line(E_MONEY, 'Пополнения', str(data.get('payments_confirmed_sum', 0)) + ' руб.')}\n"
    )
