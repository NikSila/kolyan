"""SMM / MindBox customer path scenarios.

Each scenario provides a step-by-step guide + MindBox integration tips.
All navigation via edit_message — no new messages.
"""

from __future__ import annotations

import logging

from aiogram import F, Router
from aiogram.types import CallbackQuery, InlineKeyboardMarkup

from bot_v2.ui import (
    _prices,
    btn,
    btn_webapp,
    webapp_url_valid,
    smm_scenario_text,
    header,
    sub_header,
    DIVIDER_DOTS,
    E_BACK,
    E_PHONE,
    E_ROCKET,
    E_CALENDAR,
    E_TARGET,
    E_MEGAPHONE,
    E_PACKAGE,
    E_CHECK,
    E_LIGHTNING,
    E_LINK,
    E_FIRE,
)

logger = logging.getLogger(__name__)
router = Router()


async def _safe_edit(callback: CallbackQuery, text: str, markup=None) -> None:
    try:
        if callback.message:
            await callback.message.edit_text(text, reply_markup=markup, parse_mode="HTML")
    except Exception as e:
        if "message is not modified" not in str(e):
            logger.warning("edit_text failed: %s", e)
    await callback.answer()


def _scenario_kb() -> InlineKeyboardMarkup:
    rows = []
    if webapp_url_valid():
        rows.append([btn_webapp(f"{E_PHONE} Создать в приложении")])
    rows.append([btn(f"{E_BACK} SMM-пакеты", "menu:smm")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


# ─── Quick Clip (Reels / TikTok) ────────────────────────────────

@router.callback_query(F.data == "smm:quick_clip")
async def on_quick_clip(callback: CallbackQuery) -> None:
    p = _prices()
    vid2 = p["video"] * 2
    total = p["character"] + p["script"] + p["music"] + vid2 + p["clip"]
    text = smm_scenario_text(
        title="БЫСТРЫЙ КЛИП",
        description=(
            f"{E_ROCKET} <b>15-секундный ролик для Reels/TikTok</b>\n"
            f"Идеально для быстрого охвата аудитории."
        ),
        steps=[
            f"Создай <b>персонажа</b> — загрузи фото лица бренда ({p['character']} руб.)",
            f"Напиши <b>сценарий</b> — укажи стиль «music_video», 2 сцены ({p['script']} руб.)",
            f"Сгенери <b>музыку</b> из сценария — короткий энергичный трек ({p['music']} руб.)",
            f"Сгенери <b>видео</b> — 2 сцены по 8 сек ({vid2} руб.)",
            f"<b>Собери клип</b> — видео + музыка = готовый ролик ({p['clip']} руб.)",
            f"Скачай и публикуй в Reels / TikTok / Shorts!",
        ],
        cost_estimate=f"~{total} руб.",
        mindbox_tip=(
            "Настрой триггер в MindBox: при публикации нового товара "
            "автоматически отправлять промпт в бот для генерации ролика. "
            "Webhook → /api/scripts/generate с товарным описанием."
        ),
    )
    await _safe_edit(callback, text, _scenario_kb())


# ─── Content Plan ────────────────────────────────────────────────

@router.callback_query(F.data == "smm:content_plan")
async def on_content_plan(callback: CallbackQuery) -> None:
    p = _prices()
    chars_cost = p["character"] * 3
    scripts_cost = p["script"] * 7
    music_cost = p["music"] * 3
    vid_lo = p["video"] * 9
    vid_hi = p["video"] * 12
    clips_cost = p["clip"] * 3
    total_lo = chars_cost + scripts_cost + music_cost + vid_lo + clips_cost
    total_hi = chars_cost + scripts_cost + music_cost + vid_hi + clips_cost
    text = smm_scenario_text(
        title="КОНТЕНТ-ПЛАН НА НЕДЕЛЮ",
        description=(
            f"{E_CALENDAR} <b>7 постов + 3 видеоролика</b>\n"
            f"Полная неделя контента для соцсетей."
        ),
        steps=[
            f"Создай <b>2-3 персонажа</b> — лицо бренда + маскот ({chars_cost} руб.)",
            f"Сгенери <b>7 сценариев</b> — разные стили и темы ({scripts_cost} руб.)",
            f"Из 3 лучших сгенери <b>музыку</b> ({music_cost} руб.)",
            f"Для 3 сценариев сгенери <b>видео</b> — по 3-4 сцены ({vid_lo}-{vid_hi} руб.)",
            f"Собери <b>3 клипа</b> ({clips_cost} руб.)",
            f"Текстовые посты сделай из lyrics 4 оставшихся сценариев — бесплатно!",
            f"Распредели по дням: ПН-ВС, чередуй видео и текст.",
        ],
        cost_estimate=f"~{total_lo}-{total_hi} руб.",
        mindbox_tip=(
            "Создай сегмент «подписчики соцсетей» в MindBox. "
            "Настрой автоматическую рассылку push-уведомлений "
            "при публикации нового клипа. "
            "API: отправляй file_url клипа в MindBox через операцию."
        ),
    )
    await _safe_edit(callback, text, _scenario_kb())


# ─── Promo Video ─────────────────────────────────────────────────

@router.callback_query(F.data == "smm:promo")
async def on_promo(callback: CallbackQuery) -> None:
    p = _prices()
    vid4 = p["video"] * 4
    total = p["character"] + p["script"] + p["music"] + vid4 + p["clip"]
    text = smm_scenario_text(
        title="ПРОМО-РОЛИК",
        description=(
            f"{E_TARGET} <b>30-секундная реклама продукта</b>\n"
            f"Профессиональный ролик для таргета и посевов."
        ),
        steps=[
            f"Создай <b>персонажа</b> — загрузи фото продукта или лица бренда ({p['character']} руб.)",
            f"Напиши <b>сценарий</b> в стиле «cinematic» — 4 сцены ({p['script']} руб.)",
            f"  <i>Подсказка: опиши продукт, его преимущества, CTA</i>",
            f"Сгенери <b>музыку</b> — эпичный трек под промо ({p['music']} руб.)",
            f"Сгенери <b>4 видеосцены</b> ({vid4} руб.)",
            f"<b>Собери клип</b> ({p['clip']} руб.)",
            f"Используй как креатив в таргете Яндекс / VK / TG Ads.",
        ],
        cost_estimate=f"~{total} руб.",
        mindbox_tip=(
            "Привяжи промо к товарной категории в MindBox. "
            "При запуске акции — триггер генерации ролика. "
            "Готовый клип → email-рассылка с видео-превью."
        ),
    )
    await _safe_edit(callback, text, _scenario_kb())


# ─── Stories Pack ────────────────────────────────────────────────

@router.callback_query(F.data == "smm:stories")
async def on_stories(callback: CallbackQuery) -> None:
    p = _prices()
    scripts_cost = p["script"] * 5
    music_cost = p["music"] * 5
    vid_lo = p["video"] * 5
    vid_hi = p["video"] * 10
    clips_cost = p["clip"] * 5
    total_lo = p["character"] + scripts_cost + music_cost + vid_lo + clips_cost
    total_hi = p["character"] + scripts_cost + music_cost + vid_hi + clips_cost
    text = smm_scenario_text(
        title="СТОРИС-ПАК (5 ШТ.)",
        description=(
            f"{E_MEGAPHONE} <b>5 коротких сторис для Instagram / VK</b>\n"
            f"Единый стиль, один персонаж, разные ракурсы."
        ),
        steps=[
            f"Создай <b>персонажа</b> — лицо для всех сторис ({p['character']} руб.)",
            f"Сгенери <b>5 сценариев</b> по 1-2 сцены — стиль «music_video» ({scripts_cost} руб.)",
            f"  <i>Каждый сценарий = отдельная сторис</i>",
            f"Сгенери <b>5 музыкальных треков</b> — короткие энергичные ({music_cost} руб.)",
            f"Для каждого сценария сгенери <b>1-2 видео</b> ({vid_lo}-{vid_hi} руб.)",
            f"Собери <b>5 клипов</b> ({clips_cost} руб.)",
            f"Публикуй по одной сторис в день!",
        ],
        cost_estimate=f"~{total_lo}-{total_hi} руб.",
        mindbox_tip=(
            "Настрой серию триггерных push в MindBox: "
            "каждый день в 10:00 отправляй следующую сторис "
            "из подготовленного пака. "
            "Трекай просмотры через UTM-метки."
        ),
    )
    await _safe_edit(callback, text, _scenario_kb())


# ─── Full SMM Pack ───────────────────────────────────────────────

@router.callback_query(F.data == "smm:full_pack")
async def on_full_pack(callback: CallbackQuery) -> None:
    p = _prices()
    chars_cost_lo = p["character"] * 2
    chars_cost_hi = p["character"] * 3
    scripts_cost = p["script"] * 5  # 1 main + 1 promo + 3 stories
    music_cost = p["music"] * 3
    vid_cost = p["video"] * 14
    clips_cost = p["clip"] * 5
    total = chars_cost_hi + scripts_cost + music_cost + vid_cost + clips_cost
    text = smm_scenario_text(
        title="ПОЛНЫЙ SMM-ПАКЕТ",
        description=(
            f"{E_PACKAGE} <b>Клип + Сторис + Промо = Полный комплект</b>\n"
            f"Максимальный охват на всех площадках."
        ),
        steps=[
            f"Создай <b>2-3 персонажа</b> — единый визуал ({chars_cost_lo}-{chars_cost_hi} руб.)",
            f"Сгенери <b>главный сценарий</b> — «cinematic», 4 сцены ({p['script']} руб.)",
            f"Сгенери <b>промо-сценарий</b> — «action», 4 сцены ({p['script']} руб.)",
            f"Сгенери <b>3 сторис-сценария</b> — «music_video», 2 сцены ({p['script'] * 3} руб.)",
            f"Сгенери <b>музыку</b> — 3 трека (основной, промо, сторис) ({music_cost} руб.)",
            f"Сгенери <b>все видео</b> — ~14 сцен ({vid_cost} руб.)",
            f"Собери <b>5 клипов</b>: 1 основной + 1 промо + 3 сторис ({clips_cost} руб.)",
            f"Распредели: основной клип — понедельник, промо — среда, сторис — ежедневно.",
        ],
        cost_estimate=f"~{total} руб.",
        mindbox_tip=(
            "Полная интеграция с MindBox:\n"
            f"  {E_CHECK} Сегментация: новые vs возвращённые клиенты\n"
            f"  {E_CHECK} Триггерные email с видео для новых\n"
            f"  {E_CHECK} Push-серия со сторис для активных\n"
            f"  {E_CHECK} Промо в ретаргетинге для ушедших\n"
            f"  {E_CHECK} Webhook для автогенерации при событиях"
        ),
    )
    await _safe_edit(callback, text, _scenario_kb())
