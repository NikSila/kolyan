from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Telegram
    telegram_bot_token: str
    admin_chat_id: int = 0
    webapp_url: str = "https://localhost:3000"

    # Vertex AI / Google AI
    vertex_api_key: str = ""
    google_cloud_project: str = ""
    google_cloud_location: str = "us-central1"
    google_application_credentials: str = ""
    gemini_model: str = "gemini-2.5-flash"
    lyria_model: str = "lyria-3-pro-preview"
    veo_model: str = "veo-3.1-generate-preview"
    veo_resolution: str = "720p"

    # Database
    database_url: str = "postgresql+asyncpg://kolyan:kolyan@postgres:5432/kolyan"

    # Storage
    gcs_bucket: str = ""
    media_dir: Path = PROJECT_ROOT / "media"

    # Payments
    tinkoff_payment_url: str = ""
    new_user_bonus: int = 50

    # Pricing (coins = rubles)
    price_script: int = 10
    price_character: int = 25
    price_music: int = 100
    price_video: int = 300
    price_clip: int = 400

    max_scenes: int = 4
    tmp_dir: Path = PROJECT_ROOT / "tmp"

    @property
    def characters_dir(self) -> Path:
        return Path(__file__).resolve().parent / "characters"


settings = Settings()  # type: ignore[call-arg]
