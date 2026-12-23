"""
Recommendations Routes
=======================
POST /recommendations      → personalized recommendations for current user
GET  /recommendations/similar/{app_id}  → similar games to a specific game
"""

import logging
from datetime import datetime, timezone
from typing import Optional

import pandas as pd
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from backend.api.deps import get_current_user, get_recommender
from backend.cache.redis_client import (
    cache_get, cache_set, get_redis, rec_cache_key, game_cache_key
)
from backend.database import get_db
from backend.models.models import User, SteamLibraryEntry, UserFeedback
from backend.schemas.schemas import (
    RecommendationResponse, RecommendationItem, SimilarGamesResponse, GameBase
)
from backend.config import get_settings
from backend.services.artwork_service import generate_steam_artwork_urls

log = logging.getLogger(__name__)
router = APIRouter()
# Playtime a liked game counts as
LIKED_HOURS = 30.0
settings = get_settings()


@router.post("", response_model=RecommendationResponse, summary="Get personalized recommendations")
async def get_recommendations(
    n: int = 20,
    offset: int = 0,
    force_refresh: bool = False,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    recommender=Depends(get_recommender),
    redis=Depends(get_redis),
):
    """
    Generate personalized game recommendations.

    - `n`: Number of recommendations (max 50).
    - `offset`: Rank offset for pagination/refresh.
    - `force_refresh`: Bypass Redis cache and regenerate.
    """
    n = min(n, 50)
    offset = max(0, offset)
    cache_key = f"{rec_cache_key(current_user.steam_id)}:off:{offset}"

    # Try cache first
    if not force_refresh:
        cached = await cache_get(cache_key, redis)
        if cached:
            log.info(f"Cache HIT for user {current_user.steam_id} offset={offset}")
            return RecommendationResponse(**cached)

    # Build UserContext from DB library
    lib_result = await db.execute(
        select(SteamLibraryEntry)
        .where(SteamLibraryEntry.user_id == current_user.id)
        .order_by(SteamLibraryEntry.playtime_forever.desc())
    )
    library = lib_result.scalars().all()

    feedback_result = await db.execute(
        select(UserFeedback).where(UserFeedback.user_id == current_user.id)
    )
    feedback = feedback_result.scalars().all()

    # Disliked games are left out; so are saved ones, which the wishlist already shows
    excluded = {f.app_id for f in feedback if f.feedback_type in ("dislike", "not_interested", "play_later")}

    from ml.predict import UserContext

    owned_games = [(e.app_id, (e.playtime_forever or 0) / 60.0) for e in library]

    # Favourites count like a well-played game, whether or not they are in the library
    hours = dict(owned_games)
    for f in feedback:
        if f.feedback_type == "like":
            hours[f.app_id] = max(hours.get(f.app_id, 0.0), LIKED_HOURS)
    owned_games = list(hours.items())

    top_played = sorted(owned_games, key=lambda x: x[1], reverse=True)[:10]

    context = UserContext(
        user_id=None,
        owned_games=owned_games,
        top_played_games=top_played,
        excluded_app_ids=excluded,
    )

    # Run inference
    results = recommender.recommend(context, n=n, offset=offset)

    # Enrich with game metadata from the games_df that's already loaded
    game_lookup: dict = {}
    try:
        gdf: pd.DataFrame = recommender._games_df
        for res in results:
            row = gdf[gdf["app_id"] == res.app_id]
            if not row.empty:
                r = row.iloc[0]
                game_lookup[res.app_id] = GameBase(
                    app_id=int(r["app_id"]),
                    title=str(r.get("title", "")),
                    rating=str(r.get("rating", "")) or None,
                    positive_ratio=float(r.get("positive_ratio", 0)) or None,
                    user_reviews=int(r.get("user_reviews", 0)) or None,
                    price_final=float(r.get("price_final", 0)) or None,
                    tags=r.get("tags", []) if isinstance(r.get("tags"), list) else [],
                    artwork=generate_steam_artwork_urls(int(r["app_id"])),
                )
    except Exception as e:
        log.warning(f"Game enrichment failed: {e}")

    items = [
        RecommendationItem(
            app_id=r.app_id,
            rank=r.rank,
            hybrid_score=r.hybrid_score,
            cf_score=r.cf_score,
            cb_score=r.cb_score,
            pop_score=r.pop_score,
            match_pct=r.match_pct,
            explanation=r.explanation,
            explanation_type=r.explanation_type,
            seed_game_id=r.seed_game_id,
            game=game_lookup.get(r.app_id),
            artwork=generate_steam_artwork_urls(r.app_id),
        )
        for r in results
    ]

    response = RecommendationResponse(
        recommendations=items,
        total=len(items),
        generated_at=datetime.now(timezone.utc),
        is_cold_start=context.is_cold_start,
    )

    # Cache the result
    await cache_set(cache_key, response.model_dump(), redis)

    return response


@router.get(
    "/similar/{app_id}",
    response_model=SimilarGamesResponse,
    summary="Get games similar to a specific game",
)
async def get_similar_games(
    app_id: int,
    top_k: int = 10,
    recommender=Depends(get_recommender),
    redis=Depends(get_redis),
):
    """
    Returns games most similar to the given app_id based on content embeddings.
    Used on the game detail page.
    """
    top_k = min(top_k, 20)
    cache_key = f"similar:v1:{app_id}:{top_k}"

    cached = await cache_get(cache_key, redis)
    if cached:
        return SimilarGamesResponse(**cached)

    similar = recommender.get_similar_games(app_id, top_k=top_k)

    response = SimilarGamesResponse(app_id=app_id, similar_games=similar)
    await cache_set(cache_key, response.model_dump(), redis, ttl=3600)
    return response
