"""
Pydantic Schemas
=================
Request/response models for all API endpoints.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, field_validator


# ─── Auth ─────────────────────────────────────────────────────────────────────

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int  # seconds


class SteamLoginURL(BaseModel):
    url: str


# ─── User ─────────────────────────────────────────────────────────────────────

class UserProfile(BaseModel):
    id: uuid.UUID
    steam_id: str
    username: Optional[str]
    avatar_url: Optional[str]
    profile_url: Optional[str]
    country_code: Optional[str]
    last_sync_at: Optional[datetime]
    created_at: datetime

    model_config = {"from_attributes": True}


class UserStats(BaseModel):
    total_games_owned: int
    total_playtime_hours: float
    favorite_genres: List[str]
    favorite_tags: List[str]
    total_reviews_written: int
    avg_positive_ratio: float     # avg positivity of games they own
    recently_played: List[Dict]


# ─── Game ─────────────────────────────────────────────────────────────────────

class GameBase(BaseModel):
    app_id: int
    title: str
    rating: Optional[str]
    positive_ratio: Optional[float]
    user_reviews: Optional[int]
    price_final: Optional[float]
    tags: Optional[List[str]] = []
    artwork: Optional[Dict[str, str]] = None

    model_config = {"from_attributes": True}


class GameDetail(GameBase):
    date_release: Optional[str]
    win: bool = True
    mac: bool = False
    linux: bool = False
    steam_deck: bool = False
    price_original: Optional[float]
    discount: Optional[float]
    description: Optional[str]
    popularity_score: Optional[float]


class GameSearchResult(BaseModel):
    app_id: int
    title: str
    rating: Optional[str]
    positive_ratio: Optional[float]
    price_final: Optional[float]
    tags: List[str] = []
    match_score: Optional[float] = None
    artwork: Optional[Dict[str, str]] = None


class GameSearchRequest(BaseModel):
    query: str = ""
    genres: Optional[List[str]] = None
    tags: Optional[List[str]] = None
    min_positive_ratio: Optional[float] = None
    max_price: Optional[float] = None
    min_year: Optional[int] = None
    max_year: Optional[int] = None
    rating: Optional[str] = None
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)


class GameSearchResponse(BaseModel):
    results: List[GameSearchResult]
    total: int
    page: int
    page_size: int
    total_pages: int


# ─── Recommendations ──────────────────────────────────────────────────────────

class RecommendationItem(BaseModel):
    app_id: int
    rank: int
    hybrid_score: float
    cf_score: float
    cb_score: float
    pop_score: float
    match_pct: float
    explanation: str
    explanation_type: str
    seed_game_id: Optional[int] = None
    game: Optional[GameBase] = None     # Enriched game details
    artwork: Optional[Dict[str, str]] = None


class RecommendationResponse(BaseModel):
    recommendations: List[RecommendationItem]
    total: int
    generated_at: datetime
    is_cold_start: bool
    model_version: str = "v1"


class SimilarGamesResponse(BaseModel):
    app_id: int
    similar_games: List[Dict[str, Any]]


class ExplanationResponse(BaseModel):
    app_id: int
    explanations: List[Dict[str, str]]


# ─── Feedback ─────────────────────────────────────────────────────────────────

class FeedbackRequest(BaseModel):
    app_id: int
    feedback_type: str = Field(
        ...,
        description="One of: like, dislike, own, not_interested, play_later"
    )

    @field_validator("feedback_type")
    @classmethod
    def validate_feedback_type(cls, v: str) -> str:
        allowed = {"like", "dislike", "own", "not_interested", "play_later"}
        if v not in allowed:
            raise ValueError(f"feedback_type must be one of {allowed}")
        return v


class FeedbackResponse(BaseModel):
    success: bool
    message: str


# ─── Sync ─────────────────────────────────────────────────────────────────────

class SyncResponse(BaseModel):
    success: bool
    games_synced: int
    message: str
    last_sync_at: datetime


# ─── Stats ────────────────────────────────────────────────────────────────────

class SystemStats(BaseModel):
    total_games_in_catalog: int
    total_users_in_matrix: int
    total_interactions: int
    model_version: str
    models_loaded: bool
    unique_tags: int
    cf_weight: float = 0.50
    cb_weight: float = 0.30
    pop_weight: float = 0.20
    evaluation_metrics: Optional[Dict[str, float]] = None
