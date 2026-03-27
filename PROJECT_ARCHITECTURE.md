# Kolyan Project Architecture

## 1. Product Overview

Kolyan is a Telegram-first AI clip generation platform:

- Telegram Bot provides entrypoint (`/start`) and admin tools.
- Telegram Mini App is the main UI for users.
- Backend orchestrates scripts, character assets, music/video generation, and clip assembly.
- AI stack is based on Vertex/Gemini ecosystem and FFmpeg processing.

Core flow:

1. User generates or edits script.
2. User prepares characters and music.
3. User generates scene videos from script.
4. User assembles final clip from videos (+ optional music).
5. User pays with internal balance (coins = rubles).


## 2. High-Level Architecture

- **Frontend (`frontend/`)**
  - React + TypeScript + Vite + Tailwind
  - Telegram Mini App UI
  - Polls async video job status
  - Plays media in-app (`audio`/`video`)

- **Backend (`backend/app/`)**
  - FastAPI API layer
  - SQLAlchemy models + PostgreSQL
  - Business logic: scripts, music, videos, clips, payments
  - FFmpeg assembler

- **Bot (`bot_v2/`)**
  - aiogram 3
  - `/start` + WebApp button
  - Admin payment confirmation
  - Admin statistics endpoint consumer

- **Infra**
  - Docker Compose (`postgres`, `backend`, `frontend`, `bot`)
  - Nginx reverse proxy
  - TLS via certbot


## 3. Runtime Components

### 3.1 Frontend responsibilities

- Authentication via Telegram init data header.
- User flows: Characters, Scripts, Music, Videos, Clips, Balance.
- Async video generation UX:
  - starts job,
  - polls `/api/videos/jobs/{id}`,
  - persists last job ID per script in `localStorage`.
- Cost display based on selected operation.

### 3.2 Backend responsibilities

- Validates Telegram user and resolves account.
- Applies pricing and balance checks per operation.
- Stores assets metadata in DB and files under `/media/...`.
- Handles long-running generation orchestration.
- Exposes read/write APIs for all entities.

### 3.3 Bot responsibilities

- Entry UX to Mini App.
- Admin moderation for top-ups.
- Admin-only statistics snapshot.


## 4. Data Model (conceptual)

- **User**
  - `tg_id`, profile fields, `balance`
- **Character**
  - custom/default, text descriptors, optional image
- **Script**
  - title, style, language, lyrics, music prompt, scenes JSON
- **Asset**
  - `music | video | clip`, file URL, optional `script_id`
- **VideoGenerationJob**
  - async state machine for scene generation
- **Payment**
  - top-up request lifecycle (pending/confirmed/rejected)


## 5. API Domains

- `/api/users` - user profile
- `/api/characters` - character CRUD + image operations
- `/api/scripts` - script generation/editing/deletion
- `/api/music` - generation + upload + deletion
- `/api/videos` - generation (sync/async), jobs, deletion
- `/api/clips` - clip assembly + deletion
- `/api/payments` - balance, top-up, admin confirm/reject, admin statistics


## 6. End-to-End Flow Chart

```mermaid
flowchart TD
    A[Telegram User] --> B[Telegram Bot /start]
    B --> C[Mini App button]
    C --> D[Frontend Mini App]

    D --> E[Auth Header: X-Telegram-Init-Data]
    E --> F[FastAPI Backend]
    F --> G[(PostgreSQL)]

    subgraph Script Flow
      D --> S1[Generate Script]
      S1 --> F
      F --> AI1[Gemini script generation]
      AI1 --> F
      F --> G
      F --> D
    end

    subgraph Character Flow
      D --> CH1[Create/Upload Character]
      CH1 --> F
      F --> AI2[Image/description models]
      AI2 --> F
      F --> M1[/media/characters]
      F --> G
      F --> D
    end

    subgraph Music Flow
      D --> MU1[Generate or Upload Music]
      MU1 --> F
      F --> AI3[Lyria model]
      AI3 --> F
      F --> M2[/media/music]
      F --> G
      F --> D
    end

    subgraph Video Flow
      D --> V1[Generate videos from script]
      V1 --> F
      F --> J1[Create async VideoGenerationJob]
      J1 --> G
      F --> AI4[Veo model]
      AI4 --> F
      F --> M3[/media/video]
      F --> G
      D --> V2[Poll job status]
      V2 --> F
      F --> G
      F --> D
    end

    subgraph Clip Flow
      D --> C1[Assemble Clip]
      C1 --> F
      F --> FF[FFmpeg normalize/concat/audio mix]
      FF --> M4[/media/clip]
      F --> G
      F --> D
    end

    subgraph Payments/Admin
      D --> P1[Top-up request]
      P1 --> F
      F --> G
      F --> B
      B --> AD[Admin confirm/reject]
      AD --> F
      F --> G
      AD --> ST[Admin Statistics]
      ST --> F
      F --> G
    end
```


## 7. Pricing Model (current)

- Script generation: **10 RUB**
- Character creation: **25 RUB**
- Music generation: **25 RUB**
- Video generation: **100 RUB per scene**
- Clip assembly: **5 RUB**
- New account bonus: **10 RUB**

Pricing is configured in environment and backend settings, then reflected in frontend UI.


## 8. Operational Notes

- Domain in production should be configured in:
  - `.env` -> `WEBAPP_URL=https://www.kolyan.tech`
- Media routes are proxied via frontend nginx to backend `/media`.
- Long-running operations should avoid short proxy timeouts.
- Video generation is asynchronous and job-driven.


## 9. Known Performance Considerations

- Clip assembly can be heavy due to FFmpeg processing.
- Concurrent clip requests require isolated temp files.
- Proxy timeout defaults can interrupt long operations if not tuned.
- In production, monitor:
  - backend logs,
  - nginx timeout behavior,
  - DB and disk pressure for media operations.


## 10. Repository Layout

```text
backend/         FastAPI app, models, routers, AI/FFmpeg services
bot_v2/          aiogram bot handlers and config
frontend/        Telegram Mini App frontend
media/           runtime media storage (mounted in docker)
tmp/             runtime temp files for processing
docker-compose.yml
```

