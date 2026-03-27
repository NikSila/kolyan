from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    telegram_bot_token: str
    vertex_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"
    admin_chat_id: int = 0
    webapp_url: str = "https://localhost:3000"
    backend_url: str = "http://backend:8000"


settings = Settings()  # type: ignore[call-arg]
