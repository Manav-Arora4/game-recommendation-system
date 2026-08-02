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
        cf_w = float(getattr(rec, "cf_weight", settings.CF_WEIGHT))
        cb_w = float(getattr(rec, "cb_weight", settings.CB_WEIGHT))
        pop_w = float(getattr(rec, "pop_weight", settings.POP_WEIGHT))
    except Exception:
        models_loaded = False
        total_games = 0
        total_users = 0
        total_interactions = 0
        cf_w = settings.CF_WEIGHT
        cb_w = settings.CB_WEIGHT
        pop_w = settings.POP_WEIGHT

    # Load evaluation metrics if available
    metrics = None
    metrics_path = Path("models") / "evaluation_metrics.json"
    if metrics_path.exists():
        try:
            with open(metrics_path) as f:
                metrics = json.load(f)
        except Exception:
            pass

    return SystemStats(
        total_games_in_catalog=total_games or Schema.UNIQUE_TAGS,
        total_users_in_matrix=total_users,
        total_interactions=total_interactions,
        model_version="v1.0",
        models_loaded=models_loaded,
        unique_tags=Schema.UNIQUE_TAGS,
        cf_weight=cf_w,
        cb_weight=cb_w,
        pop_weight=pop_w,
        evaluation_metrics=metrics,
    )
