# Колян V2

Telegram Mini App для генерации видеоклипов с ИИ.

## Архитектура

- **Frontend** — React + TypeScript + Vite + TailwindCSS (Telegram Mini App)
- **Backend** — FastAPI + SQLAlchemy + PostgreSQL
- **Bot** — aiogram 3 (slim: /start, voice, admin payments)
- **AI** — Vertex AI (Gemini для сценариев, Lyria 3 Pro для музыки, Veo 3.1 для видео)
- **Assembly** — FFmpeg

## Запуск

```bash
cp .env.example .env
# Заполни .env своими ключами

docker compose up --build
```

- Frontend: http://localhost:3000
- Backend API: http://localhost:8000/api/health
- Swagger: http://localhost:8000/docs

## Структура

```
backend/       FastAPI backend + services + DB models
bot_v2/        Slim Telegram bot (aiogram 3)
frontend/      React Mini App
docker-compose.yml
```

## Ценообразование

| Услуга       | Стоимость |
|-------------|-----------|
| Сценарий    | 10₽       |
| Персонаж    | 25₽       |
| Музыка      | 100₽      |
| Видео       | 300₽      |
| Клип        | 400₽      |

Бонус при регистрации: 50₽
