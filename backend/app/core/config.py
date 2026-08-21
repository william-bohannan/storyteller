from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
REPO_DIR = BACKEND_DIR.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(REPO_DIR / ".env", BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "jarvis"
    debug: bool = False
    api_host: str = "127.0.0.1"
    api_port: int = 8001
    cookie_path: str = "/storyteller"

    test_user: str = ""
    test_password: str = ""
    auth_secret: str = ""

    database_url: str = "postgresql+asyncpg://jarvis:jarvis@localhost:5432/jarvis"
    redis_url: str = "redis://localhost:6379/0"

    zen_api_key: str = ""
    zen_base_url: str = "https://opencode.ai/zen/v1"
    zen_model: str = "grok-4.6"

    xai_api_key: str = ""
    xai_base_url: str = "https://api.x.ai/v1"
    xai_model: str = "grok-4.6"
    xai_image_model: str = "grok-imagine-image-2.0"

    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:3000"])
    media_dir: Path = Field(default=BACKEND_DIR / "data")

    @field_validator("media_dir", mode="after")
    @classmethod
    def resolve_media_dir(cls, value: Path) -> Path:
        if not value.is_absolute():
            return (BACKEND_DIR / value).resolve()
        return value

    @property
    def audio_dir(self) -> Path:
        path = self.media_dir / "audio"
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def image_dir(self) -> Path:
        path = self.media_dir / "images"
        path.mkdir(parents=True, exist_ok=True)
        return path


settings = Settings()
settings.media_dir.mkdir(parents=True, exist_ok=True)
