"""
Feedback Routes
================
POST /feedback  → record user feedback (like/dislike/not_interested/play_later)
GET  /feedback  → get user's feedback history
"""

import logging
from datetime import datetime, timezone
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete

from backend.api.deps import get_current_user
from backend.cache.redis_client import cache_delete, get_redis, rec_cache_key
from backend.database import get_db
from backend.models.models import User, UserFeedback
from backend.schemas.schemas import FeedbackRequest, FeedbackResponse

log = logging.getLogger(__name__)
router = APIRouter()


@router.post("", response_model=FeedbackResponse, summary="Submit game feedback")
async def submit_feedback(
    payload: FeedbackRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    redis=Depends(get_redis),
):
    """
    Record user feedback for a game.

    Feedback types:
    - **like**: User wants more games like this
    - **dislike**: User does not enjoy this type of game
    - **not_interested**: Exclude from future recommendations
    - **play_later**: Save for later
    - **own**: User already owns this game
    """
    # Upsert feedback
    result = await db.execute(
        select(UserFeedback).where(
            UserFeedback.user_id == current_user.id,
            UserFeedback.app_id == payload.app_id,
        )
    )
    existing = result.scalar_one_or_none()

    if existing:
        existing.feedback_type = payload.feedback_type
        existing.updated_at = datetime.now(timezone.utc)
    else:
        entry = UserFeedback(
            user_id=current_user.id,
            app_id=payload.app_id,
            feedback_type=payload.feedback_type,
        )
        db.add(entry)

    await db.commit()

    # Invalidate recommendation cache so next request regenerates
    await cache_delete(rec_cache_key(current_user.steam_id), redis)

    return FeedbackResponse(success=True, message=f"Feedback '{payload.feedback_type}' recorded.")


@router.get("", summary="Get user feedback history")
async def get_feedback(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(UserFeedback)
        .where(UserFeedback.user_id == current_user.id)
        .order_by(UserFeedback.created_at.desc())
    )
    entries = result.scalars().all()
    return [
        {
            "app_id": e.app_id,
            "feedback_type": e.feedback_type,
            "created_at": e.created_at,
        }
        for e in entries
    ]


@router.delete("/{app_id}", summary="Remove feedback for a game")
async def delete_feedback(
    app_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    redis=Depends(get_redis),
):
    await db.execute(
        delete(UserFeedback).where(
            UserFeedback.user_id == current_user.id,
            UserFeedback.app_id == app_id,
        )
    )
    await db.commit()
    await cache_delete(rec_cache_key(current_user.steam_id), redis)
    return {"success": True}
