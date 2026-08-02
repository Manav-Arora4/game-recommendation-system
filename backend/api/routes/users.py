"""
User Routes
============
GET  /user          → current user profile
GET  /user/stats    → playtime, genres, top games
GET  /user/library  → owned games from DB
"""

import logging
from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from backend.api.deps import get_current_user
from backend.database import get_db
from backend.models.models import User, SteamLibraryEntry
from backend.schemas.schemas import UserProfile, UserStats

log = logging.getLogger(__name__)
router = APIRouter()


@router.get("", response_model=UserProfile, summary="Get current user profile")
async def get_user(current_user: User = Depends(get_current_user)):
    return current_user


@router.get("/stats", response_model=UserStats, summary="Get user statistics")
async def get_user_stats(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Returns computed statistics from the user's Steam library:
    - Total games and playtime
    - Favorite genres/tags (from top played games)
    - Recently played games
    """
    result = await db.execute(
        select(SteamLibraryEntry)
        .where(SteamLibraryEntry.user_id == current_user.id)
        .order_by(SteamLibraryEntry.playtime_forever.desc())
    )
    library = result.scalars().all()

    total_games = len(library)
    total_playtime_minutes = sum(e.playtime_forever or 0 for e in library)
    total_playtime_hours = round(total_playtime_minutes / 60, 1)

    # Top 10 most played games for recently played / favorite detection
    top_games = [
        {
            "app_id": e.app_id,
            "playtime_hours": round((e.playtime_forever or 0) / 60, 1),
        }
        for e in library[:10]
    ]

    # Enrich genres and tags from loaded recommender games_df if available
    fav_genres: list = []
    try:
        from backend.main import get_recommender
        recommender = get_recommender()
        gdf = recommender._games_df
        found_tags: list = []
        for e in library[:10]:
            row = gdf[gdf["app_id"] == e.app_id]
            if not row.empty:
                tags = row.iloc[0].get("tags", [])
                if isinstance(tags, list):
                    found_tags.extend(tags)
        if found_tags:
            from collections import Counter
            fav_genres = [t for t, _ in Counter(found_tags).most_common(4)]
    except Exception:
        pass

    return UserStats(
        total_games_owned=total_games,
        total_playtime_hours=total_playtime_hours,
        favorite_genres=fav_genres,
        favorite_tags=fav_genres,
        total_reviews_written=0,
        avg_positive_ratio=0.0,
        recently_played=top_games,
    )


@router.get("/library", summary="Get owned games from Steam library")
async def get_library(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(SteamLibraryEntry)
        .where(SteamLibraryEntry.user_id == current_user.id)
        .order_by(SteamLibraryEntry.playtime_forever.desc())
    )
    library = result.scalars().all()

    # Get games_df for title and artwork enrichment
    gdf = None
    try:
        from backend.main import get_recommender
        recommender = get_recommender()
        gdf = recommender._games_df
    except Exception:
        pass

    from backend.services.artwork_service import generate_steam_artwork_urls

    enriched = []
    for e in library:
        title = e.game_name or f"Game {e.app_id}"
        pos_ratio = 85.0
        tags = []
        if gdf is not None:
            row = gdf[gdf["app_id"] == e.app_id]
            if not row.empty:
                r = row.iloc[0]
                title = str(r.get("title") or e.game_name or title)
                pos_ratio = float(r.get("positive_ratio", 85.0) or 85.0)
                tags = r.get("tags", []) if isinstance(r.get("tags"), list) else []

        enriched.append({
            "app_id": e.app_id,
            "title": title,
            "playtime_forever": e.playtime_forever or 0,
            "playtime_hours": round((e.playtime_forever or 0) / 60, 1),
            "playtime_2weeks_hours": round((e.playtime_2weeks or 0) / 60, 1),
            "positive_ratio": pos_ratio,
            "tags": tags,
            "artwork": generate_steam_artwork_urls(e.app_id),
        })

    return enriched
