"""
Backend Configuration
======================
Pydantic BaseSettings — reads from .env file automatically.
Deployment target: Render Free + Neon PostgreSQL + Upstash Redis (optional).
"""

from functools import lru_cache
from typing import List, Optional
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import field_validator


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", case_sensitive=False, extra="ignore")

    # ─── App ──────────────────────────────────────────────────────────────────
    APP_NAME: str = "Steam Game Recommender"
    APP_VERSION: str = "1.0.0"
    APP_ENV: str = "development"          # set to 'production' on Render
    DEBUG: bool = False
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000

    # ─── CORS ─────────────────────────────────────────────────────────────────
    CORS_ORIGINS: str = "http://localhost:5173,http://localhost:3000,http://127.0.0.1:5173,http://localhost:4173"

    @property
    def cors_origins_list(self) -> List[str]:
        raw = self.CORS_ORIGINS.strip().strip('"').strip("'")
        if raw == "*":
            return ["*"]
        items = [o.strip().strip('"').strip("'").rstrip("/") for o in raw.split(",") if o.strip()]
        return items if items else ["*"]

    @property
    def is_production(self) -> bool:
        return self.APP_ENV == "production"

    # ─── Database (Neon PostgreSQL free tier) ──────────────────────────────────
    DATABASE_URL: str = "postgresql+asyncpg://steamuser:steampass@localhost:5432/steam_recommender"

    # ─── Redis (Upstash free tier — optional) ─────────────────────────────────
    # Set to None or omit from .env to disable caching gracefully
    REDIS_URL: Optional[str] = None
    REDIS_RECOMMENDATION_TTL: int = 3600   # 1 hour
    REDIS_GAME_CACHE_TTL: int = 86400      # 24 hours

    # ─── JWT ──────────────────────────────────────────────────────────────────
    JWT_SECRET_KEY: str = "change-me-to-a-real-secret"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 10080        # 7 days

    # ─── Steam ────────────────────────────────────────────────────────────────
    STEAM_API_KEY: Optional[str] = None   # Optional: degrades gracefully if missing
    STEAM_REALM: str = "http://localhost:3000"
    STEAM_OPENID_URL: str = "https://steamcommunity.com/openid/login"
    STEAM_API_BASE: str = "https://api.steampowered.com"

    # ─── ML (Optimal Ablation Stage 4) ──────────────────────────────────────────
    CF_WEIGHT: float = 0.65
    CB_WEIGHT: float = 0.35
    POP_WEIGHT: float = 0.00
    TOP_N_RECOMMENDATIONS: int = 20
    USE_GPU: bool = False                  # Free tier: CPU only


@lru_cache
def get_settings() -> Settings:
    return Settings()
