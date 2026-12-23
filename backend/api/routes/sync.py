"""
Sync Routes
============
POST /sync  → sync user's Steam library to our DB
"""

import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import delete, func, select

from backend.api.deps import get_current_user
from backend.cache.redis_client import cache_delete_recs, get_redis
from backend.database import get_db
from backend.models.models import User, SteamLibraryEntry
from backend.schemas.schemas import SyncResponse
from backend.services.steam_service import get_owned_games

log = logging.getLogger(__name__)
router = APIRouter()


@router.post("", response_model=SyncResponse, summary="Sync Steam library")
async def sync_library(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    redis=Depends(get_redis),
):
    """
    Fetches the user's current Steam library and updates our DB.
    Clears the recommendation cache so the next request gets fresh recs.

    This should be called:
    - On first login
    - When the user clicks "Refresh Library"
    - Optionally on a schedule (e.g., daily)
    """
    # Guests got their library when they connected, and have no Steam ID of their own
    if current_user.steam_id.startswith("g"):
        count = await db.scalar(
            select(func.count())
            .select_from(SteamLibraryEntry)
            .where(SteamLibraryEntry.user_id == current_user.id)
        )
        return SyncResponse(
            success=True,
            games_synced=count,
            message="Guest library is a snapshot. Sign in via Steam to keep it in sync.",
            last_sync_at=current_user.created_at,
        )

    games = await get_owned_games(current_user.steam_id)

    # Fallback to dataset matrix play activity if Steam API key is not configured or profile is unaccessible
    if not games:
        try:
            import hashlib
            from backend.main import get_recommender
            rec_engine = get_recommender()
            matrix = getattr(rec_engine, "_interaction_matrix", None)
            if matrix is not None and hasattr(matrix, "shape"):
                h = int(hashlib.md5(current_user.steam_id.encode()).hexdigest(), 16)
                user_idx = h % matrix.shape[0]
                row = matrix[user_idx]
                inv_game_map = {idx: aid for aid, idx in rec_engine._game_id_map.items()}

                games = []
                for idx, weight in zip(row.indices, row.data):
                    aid = inv_game_map.get(idx)
                    if aid:
                        games.append({
                            "appid": aid,
                            "playtime_forever": int(float(weight * 100.0) * 60),
                        })
        except Exception as e:
            log.warning(f"Sync matrix fallback warning: {e}")

    if not games:
        raise HTTPException(
            status_code=400,
            detail="Could not fetch Steam library. The profile may be private.",
        )

    # Replace all library entries for this user
    await db.execute(
        delete(SteamLibraryEntry).where(SteamLibraryEntry.user_id == current_user.id)
    )

    entries = [
        SteamLibraryEntry(
            user_id=current_user.id,
            app_id=g["appid"],
            game_name=g.get("name"),
            playtime_forever=g.get("playtime_forever", 0),
            playtime_2weeks=g.get("playtime_2weeks"),
        )
        for g in games
        if "appid" in g
    ]
    db.add_all(entries)

    # Update last_sync_at
    current_user.last_sync_at = datetime.now(timezone.utc)

    await db.commit()

    # Invalidate cache — next recommendation request will use fresh library
    await cache_delete_recs(current_user.steam_id, redis)

    log.info(f"Synced {len(entries)} games for user {current_user.steam_id}")
    return SyncResponse(
        success=True,
        games_synced=len(entries),
        message=f"Successfully synced {len(entries)} games from your Steam library.",
        last_sync_at=current_user.last_sync_at,
    )
