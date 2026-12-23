"""
Backend Configuration
======================
Pydantic BaseSettings — reads from .env file automatically.
Deployment target: Render Free + Neon PostgreSQL + Upstash Redis (optional).
"""

import logging
import secrets
from functools import lru_cache
from typing import List, Optional
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import field_validator

from ml.config import HYBRID

log = logging.getLogger(__name__)

# Secrets that are published in this repo, so anyone could sign tokens with them
PUBLIC_JWT_SECRETS = {"", "change-me-to-a-real-secret", "change_me_to_a_random_64_char_hex_string"}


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

    # Public URL of this API, used to check Steam sign-in responses.
    # Render sets RENDER_EXTERNAL_URL by itself.
    BACKEND_URL: Optional[str] = None
    RENDER_EXTERNAL_URL: Optional[str] = None

    # Website people are sent back to after Steam sign-in.
    # Falls back to STEAM_REALM, which used to serve this purpose.
    FRONTEND_URL: Optional[str] = None

    # ─── Steam ────────────────────────────────────────────────────────────────
    STEAM_API_KEY: Optional[str] = None   # Optional: degrades gracefully if missing
    STEAM_REALM: str = "http://localhost:3000"
    STEAM_OPENID_URL: str = "https://steamcommunity.com/openid/login"
    STEAM_API_BASE: str = "https://api.steampowered.com"

    # ─── ML (Optimal Ablation Stage 4) ──────────────────────────────────────────
    CF_WEIGHT: float = HYBRID.cf_weight
    CB_WEIGHT: float = HYBRID.cb_weight
    POP_WEIGHT: float = HYBRID.pop_weight
    TOP_N_RECOMMENDATIONS: int = 20
    USE_GPU: bool = False                  # Free tier: CPU only


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    if settings.JWT_SECRET_KEY in PUBLIC_JWT_SECRETS:
        log.warning("JWT_SECRET_KEY is not set: using a random one, so logins end when the server restarts.")
        settings.JWT_SECRET_KEY = secrets.token_hex(32)
    return settings
