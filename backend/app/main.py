import logging
import sys

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from backend.app.config import settings
from backend.app.services import genai_client  # noqa: F401 — Vertex SDK LRO patches on import
from backend.app.db import engine
from backend.app.models import Base
from backend.app.routers import characters, clips, music, payments, scripts, users, videos

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    stream=sys.stdout,
)

app = FastAPI(title="Kolyan API", version="2.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(users.router, prefix="/api/users", tags=["users"])
app.include_router(characters.router, prefix="/api/characters", tags=["characters"])
app.include_router(scripts.router, prefix="/api/scripts", tags=["scripts"])
app.include_router(music.router, prefix="/api/music", tags=["music"])
app.include_router(videos.router, prefix="/api/videos", tags=["videos"])
app.include_router(clips.router, prefix="/api/clips", tags=["clips"])
app.include_router(payments.router, prefix="/api/payments", tags=["payments"])

settings.media_dir.mkdir(parents=True, exist_ok=True)
settings.tmp_dir.mkdir(parents=True, exist_ok=True)

app.mount("/media", StaticFiles(directory=str(settings.media_dir)), name="media")


@app.on_event("startup")
async def startup():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


@app.get("/api/health")
async def health():
    return {"status": "ok", "version": "2.0"}
