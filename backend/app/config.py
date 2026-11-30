"""Application configuration loaded from environment variables (Appendix D)."""

from __future__ import annotations

import os
from dataclasses import dataclass


class ConfigError(RuntimeError):
    """Raised when required configuration is missing or invalid."""


@dataclass(frozen=True)
class Settings:
    database_url: str
    cors_origins: tuple[str, ...]
    content_dir: str
    card_budget_s: float
    min_ink_ratio: float
    max_drawing_bytes: int
    gemini_api_key: str
    gemini_model: str
    gemini_timeout_s: float
    gemini_max_per_session: int
    gemini_daily_cap: int
    ai_cache: bool
    pexels_api_key: str
    image_timeout_s: float
    image_cache_file: str
    log_level: str


def _parse_bool(value: str) -> bool:
    return value.strip().lower() in {"1", "true", "yes", "on"}


def load_settings() -> Settings:
    """Load and validate all settings from environment variables."""
    database_url = os.getenv("DATABASE_URL", "").strip()
    if not database_url:
        raise ConfigError(
            "DATABASE_URL environment variable is required and must not be empty."
        )

    raw_origins = os.getenv("CORS_ORIGINS", "http://localhost:5173")
    cors_origins = tuple(
        origin.strip() for origin in raw_origins.split(",") if origin.strip()
    )

    return Settings(
        database_url=database_url,
        cors_origins=cors_origins,
        content_dir=os.getenv("CONTENT_DIR", "../content"),
        card_budget_s=float(os.getenv("CARD_BUDGET_S", "7")),
        min_ink_ratio=float(os.getenv("MIN_INK_RATIO", "0.01")),
        max_drawing_bytes=int(os.getenv("MAX_DRAWING_BYTES", "300000")),
        gemini_api_key=os.getenv("GEMINI_API_KEY", "").strip(),
        gemini_model=os.getenv("GEMINI_MODEL", "gemini-2.0-flash").strip(),
        gemini_timeout_s=float(os.getenv("GEMINI_TIMEOUT_S", "8")),
        gemini_max_per_session=int(os.getenv("GEMINI_MAX_PER_SESSION", "6")),
        gemini_daily_cap=int(os.getenv("GEMINI_DAILY_CAP", "300")),
        ai_cache=_parse_bool(os.getenv("AI_CACHE", "on")),
        pexels_api_key=os.getenv("PEXELS_API_KEY", "").strip(),
        image_timeout_s=float(os.getenv("IMAGE_TIMEOUT_S", "4")),
        image_cache_file=os.getenv("IMAGE_CACHE_FILE", "backend/images/cache.json"),
        log_level=os.getenv("LOG_LEVEL", "info").strip().lower(),
    )
