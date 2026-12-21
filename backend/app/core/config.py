"""Application configuration."""

from __future__ import annotations

from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent.parent
STORAGE_DIR = BASE_DIR / "storage"
UPLOADS_DIR = STORAGE_DIR / "uploads"
MASKS_DIR = STORAGE_DIR / "masks"
DEBUG_DIR = STORAGE_DIR / "debug"

for _d in (STORAGE_DIR, UPLOADS_DIR, MASKS_DIR, DEBUG_DIR):
    _d.mkdir(parents=True, exist_ok=True)


class Settings(BaseSettings):
    app_name: str = "Lost & Found Smart System v2"
    secret_key: str = "dev-secret-change-in-production-lost-found-v2"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24 * 7
    database_url: str = f"sqlite:///{(BASE_DIR / 'lost_found.db').as_posix()}"
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]

    model_config = SettingsConfigDict(env_file=".env")


settings = Settings()
