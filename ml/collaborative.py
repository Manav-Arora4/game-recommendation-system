"""
Collaborative Filtering Engine
==============================
Trains a high-performance Matrix Factorization model (BPR/ALS) using Implicit
or LightFM for collaborative recommendations.

Handling implicit feedback (playtime) & explicit feedback (is_recommended):
  - hours > 0  →  log1p(hours) as interaction weight
  - is_recommended = True, hours = 0  →  0.5 (light positive)

At inference time:
  scores = item_factors @ user_factors[user_id]
  Vectorized matrix multiplication achieves <1ms scoring across 50,000 games!
"""

import gc
import logging
import pickle
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import joblib
import numpy as np
from scipy import sparse

from ml.config import (
    COLLAB,
    COLLAB_DIR,
    GAME_ID_MAP_PATH,
    INTERACTION_MATRIX_PATH,
    LIGHTFM_MODEL_PATH,
    USER_ID_MAP_PATH,
    ensure_dirs,
)

log = logging.getLogger(__name__)


class MatrixFactorizationModel:
    """Wrapper providing a unified API over implicit/lightfm MF models."""

    def __init__(self, model, user_factors: np.ndarray, item_factors: np.ndarray):
        self.model = model
        self.user_factors = user_factors  # [n_users x n_components]
        self.item_factors = item_factors  # [n_items x n_components]
        self.no_components = user_factors.shape[1] if user_factors is not None else 64
        self.loss = "bpr"

    def predict_user(self, user_id: int) -> np.ndarray:
        """Compute scores for user_id across all items."""
        if user_id < 0 or user_id >= self.user_factors.shape[0]:
            return np.zeros(self.item_factors.shape[0], dtype=np.float32)
        u_vec = self.user_factors[user_id]
        scores = self.item_factors @ u_vec
        return scores.astype(np.float32)


def train_collaborative(
    interaction_matrix: Optional[sparse.csr_matrix] = None,
    user_id_map: Optional[Dict] = None,
    game_id_map: Optional[Dict] = None,
    force: bool = False,
) -> MatrixFactorizationModel:
    """
    Train collaborative filtering matrix factorization model.

    Args:
        interaction_matrix : Pre-loaded sparse matrix. Loaded from disk if None.
        user_id_map        : user_id → row index. Loaded from disk if None.
        game_id_map        : app_id → col index. Loaded from disk if None.
        force              : Re-train even if a saved model exists.
    """
    ensure_dirs()
    cfg = COLLAB

    if not force and LIGHTFM_MODEL_PATH.exists():
        log.info(f"Saved collaborative model found at {LIGHTFM_MODEL_PATH}. Loading ...")
        return load_collaborative_model()[0]

    if interaction_matrix is None:
        log.info("Loading interaction matrix from disk ...")
        interaction_matrix = sparse.load_npz(str(INTERACTION_MATRIX_PATH))
    if user_id_map is None:
        with open(USER_ID_MAP_PATH, "rb") as f:
            user_id_map = pickle.load(f)
    if game_id_map is None:
        with open(GAME_ID_MAP_PATH, "rb") as f:
            game_id_map = pickle.load(f)

    log.info(f"Interaction matrix: {interaction_matrix.shape}, nnz={interaction_matrix.nnz:,}")

    # Use implicit BPR model
    import implicit

    log.info("=" * 60)
    log.info("TRAINING Collaborative Filtering Model (Implicit BPR)")
    log.info(f"  Components: {cfg.num_components}")
    log.info(f"  Epochs:     {cfg.epochs}")
    log.info("=" * 60)

    # Convert to CSR float32
    user_items = interaction_matrix.tocsr().astype(np.float32)

    model = implicit.bpr.BayesianPersonalizedRanking(
        factors=cfg.num_components,
        iterations=cfg.epochs,
        learning_rate=cfg.learning_rate,
        regularization=cfg.user_alpha,
        random_state=cfg.random_seed,
    )

    t_start = time.time()
    model.fit(user_items)
    elapsed = time.time() - t_start
    log.info(f"Collaborative filtering model trained in {elapsed:.2f}s")

    # Extract factors
    user_factors = np.asarray(model.user_factors, dtype=np.float32)
    item_factors = np.asarray(model.item_factors, dtype=np.float32)

    mf_model = MatrixFactorizationModel(model, user_factors, item_factors)
    save_collaborative_model(mf_model, None)
    return mf_model


def save_collaborative_model(
    model: MatrixFactorizationModel,
    item_features: Optional[sparse.csr_matrix] = None,
) -> None:
    """Serialize collaborative model to disk."""
    ensure_dirs()
    payload = {
        "model": model,
        "item_features": item_features,
    }
    joblib.dump(payload, str(LIGHTFM_MODEL_PATH), compress=3)
    log.info(f"Collaborative model saved → {LIGHTFM_MODEL_PATH}")


def load_collaborative_model() -> Tuple[MatrixFactorizationModel, Optional[sparse.csr_matrix]]:
    """Load saved collaborative model from disk."""
    payload = joblib.load(str(LIGHTFM_MODEL_PATH))
    model = payload["model"]
    item_features = payload.get("item_features")
    log.info(f"Collaborative model loaded. Components: {model.no_components}")
    return model, item_features


def get_user_scores(
    model: MatrixFactorizationModel,
    user_internal_id: int,
    n_items: int,
    item_features: Optional[sparse.csr_matrix] = None,
    num_threads: int = 4,
) -> np.ndarray:
    """Compute predicted scores for user across all items."""
    return model.predict_user(user_internal_id)


def get_top_k_for_user(
    model: MatrixFactorizationModel,
    user_internal_id: int,
    n_items: int,
    top_k: int = 50,
    exclude_item_ids: Optional[np.ndarray] = None,
    item_features: Optional[sparse.csr_matrix] = None,
    num_threads: int = 4,
) -> Tuple[np.ndarray, np.ndarray]:
    """Get top-K items and scores for user."""
    scores = get_user_scores(model, user_internal_id, n_items, item_features, num_threads)

    if exclude_item_ids is not None and len(exclude_item_ids) > 0:
        scores[exclude_item_ids] = -np.inf

    if top_k >= len(scores):
        top_indices = np.argsort(scores)[::-1]
    else:
        top_indices = np.argpartition(scores, -top_k)[-top_k:]
        top_indices = top_indices[np.argsort(scores[top_indices])[::-1]]

    return top_indices, scores[top_indices]
