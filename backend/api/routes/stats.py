"""
Stats Routes
=============
GET /stats → system-level statistics (catalog size, model status, etc.)
"""

import pandas as pd
from fastapi import APIRouter, Request

from backend.schemas.schemas import SystemStats
from ml.config import Schema

router = APIRouter()


@router.get("", response_model=SystemStats, summary="System statistics")
async def get_stats(request: Request):
    """Returns what the running recommender is actually using."""
    try:
        rec = request.app.state.get_recommender()
        games = rec._games_df
    except Exception:
        games = None

    if games is None:
        return SystemStats(models_loaded=False, total_games_in_catalog=0, recommendable_games=0,
                           unique_tags=Schema.UNIQUE_TAGS, newest_release=None, uses_player_data=False, player_weight=0,
                           content_weight=0, popularity_weight=0)

    from ml.predict import MIN_REC_REVIEWS

    uses_players = rec._neighbors is not None
    newest = pd.to_datetime(games["date_release"]).max() if "date_release" in games else None
    return SystemStats(
        models_loaded=True,
        total_games_in_catalog=len(games),
        recommendable_games=int((games["user_reviews"] >= MIN_REC_REVIEWS).sum()),
        unique_tags=len({t for tags in games["tags"] for t in tags}),
        newest_release=None if newest is None or pd.isna(newest) else newest.date().isoformat(),
        uses_player_data=uses_players,
        player_weight=rec.cf_weight if uses_players else 0,
        # Without player data the ranking is text similarity plus popularity (see predict.py)
        content_weight=rec.cb_weight if uses_players else 0.7,
        popularity_weight=rec.pop_weight if uses_players else 0.3,
    )
