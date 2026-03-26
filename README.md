# Колян — Telegram-бот для генерации видеоклипов

Колян — это простой уралмашевский пацан, который по твоему запросу замутит полноценный музыкальный клип: напишет сценарий, сгенерирует музыку и видео, и соберёт всё в один файл.

## Стек

- **Python 3.12** + aiogram 3
- **Google Gemini** — AI-сценарист (личность Коляна)
- **Google Lyria 3 Pro** — генерация музыки с текстом
- **Veo 3 (fal.ai)** — SOTA генерация видео
- **FFmpeg** — сборка финального клипа
- **OpenAI Whisper** — распознавание голосовых сообщений

## Быстрый старт

### 1. Клонируй и настрой окружение

```bash
cp .env.example .env
# Заполни API-ключи в .env
```

### 2. Запуск через Docker

```bash
docker compose up --build
```

### 3. Запуск локально

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m bot.main
```

## API-ключи

| Переменная | Где взять |
|---|---|
| `TELEGRAM_BOT_TOKEN` | [@BotFather](https://t.me/BotFather) |
| `GEMINI_API_KEY` | [Google AI Studio](https://aistudio.google.com/apikey) |
| `FAL_API_KEY` | [fal.ai](https://fal.ai/dashboard/keys) |
| `OPENAI_API_KEY` | [OpenAI](https://platform.openai.com/api-keys) (для голосовых) |

## Как работает

1. Ты кидаешь Коляну тему (текстом или голосовым)
2. Gemini пишет сценарий: название, текст песни, описания сцен
3. Параллельно генерируются музыка (Lyria 3 Pro) и видео (Veo 3)
4. FFmpeg склеивает клипы и накладывает музыку
5. Готовый клип отправляется тебе в чат

## Персонажи

Библиотека персонажей находится в `bot/characters/library.yaml`. Можно добавлять своих — AI-агент будет использовать их в сценариях.
