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
    # Gemini Developer API key (used only for music generation in this project).
    gemini_api_key: str = ""
    music_provider: str = "gemini"
    music_model: str = "lyria-3-pro-preview"
    music_allow_fallback: bool = False
    google_cloud_project: str = ""
    google_cloud_location: str = "us-central1"
    google_application_credentials: str = ""
    gemini_model: str = "gemini-2.5-flash"
    # Nano Banana Pro (Gemini 3 Pro Image) is used for character photo->description and
    # reverse direction: description->image (Vertex).
    nano_banana_model: str = "gemini-3-pro-image-preview"
    veo_model: str = "veo-3.1-generate-preview"
    veo_resolution: str = "720p"

    # Database
    database_url: str = "postgresql+asyncpg://kolyan:kolyan@postgres:5432/kolyan"

    # Storage
    gcs_bucket: str = ""
    media_dir: Path = PROJECT_ROOT / "media"

    # Payments
    tinkoff_payment_url: str = ""
    new_user_bonus: int = 10

    # Pricing (coins = rubles)
    price_script: int = 10
    price_character: int = 25
    price_music: int = 25
    price_video: int = 100
    price_clip: int = 5

    max_scenes: int = 4
    tmp_dir: Path = PROJECT_ROOT / "tmp"

    @property
    def characters_dir(self) -> Path:
        return Path(__file__).resolve().parent / "characters"


settings = Settings()  # type: ignore[call-arg]
