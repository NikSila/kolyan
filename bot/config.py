from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    telegram_bot_token: str
    vertex_api_key: str

    # Tuning knobs
    gemini_model: str = "gemini-2.5-flash"
    lyria_model: str = "lyria-3-pro-preview"
    veo_model: str = "veo-3.1-generate-preview"
    veo_resolution: str = "720p"
    max_scenes: int = 4

    tmp_dir: Path = PROJECT_ROOT / "tmp"

    @property
    def characters_dir(self) -> Path:
        return Path(__file__).resolve().parent / "characters"


settings = Settings()  # type: ignore[call-arg]
