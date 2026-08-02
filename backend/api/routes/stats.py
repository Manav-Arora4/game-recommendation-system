"""
Stats Routes
=============
GET /stats → system-level statistics (catalog size, model status, etc.)
"""

import json
import logging
from pathlib import Path

from fastapi import APIRouter, Request

from backend.config import get_settings
from backend.schemas.schemas import SystemStats
from ml.config import Schema, GAME_ID_MAP_PATH, USER_ID_MAP_PATH, INTERACTION_MATRIX_PATH

log = logging.getLogger(__name__)
router = APIRouter()
settings = get_settings()


@router.get("", response_model=SystemStats, summary="System statistics")
async def get_stats(request: Request):
    """Returns model status, catalog size, and evaluation metrics."""
    try:
        rec = request.app.state.get_recommender()
        models_loaded = True
        total_games = len(rec._game_id_map) if rec._game_id_map else 0
        total_users = rec._interaction_matrix.shape[0] if rec._interaction_matrix is not None else 0
        total_interactions = rec._interaction_matrix.nnz if rec._interaction_matrix is not None else 0
    except Exception:
        models_loaded = False
        total_games = 0
        total_users = 0
        total_interactions = 0

    # Load evaluation metrics if available
    metrics = None
    metrics_path = Path("models") / "evaluation_metrics.json"
    if metrics_path.exists():
        with open(metrics_path) as f:
            metrics = json.load(f)

    return SystemStats(
        total_games_in_catalog=total_games or Schema.UNIQUE_TAGS,  # fallback to known schema count
        total_users_in_matrix=total_users,
        total_interactions=total_interactions,
        model_version="v1",
        models_loaded=models_loaded,
        unique_tags=Schema.UNIQUE_TAGS,
        evaluation_metrics=metrics,
    )
