"""
Content-Based Recommendation
==============================
Uses pre-built FAISS index (from ml/embeddings.py) to find semantically
similar games based on tags, description, and title embeddings.

This module provides two modes of content-based recommendation:

1. Library-based: Given a user's owned game IDs, find games similar to
   the centroid of their library embedding. Good for general recommendations.

2. Seed-based: Given specific "anchor" game IDs (e.g., most-played games),
   find games most similar to those specific titles. Better for explanation
   ("Because you played Elden Ring...").

The module is STATELESS at import time — all heavy objects (embeddings, FAISS)
are passed in as arguments or loaded on demand. This makes it safe to use in
the FastAPI lifespan context without global state issues.
"""

import logging
import pickle
from typing import Dict, List, Optional, Set, Tuple

import numpy as np

from ml.config import (
    EMBEDDING,
    GAME_EMBEDDINGS_PATH,
    GAME_ID_TO_IDX_PATH,
)

log = logging.getLogger(__name__)


# ─── Loader helpers ───────────────────────────────────────────────────────────

def load_content_artifacts() -> Tuple[np.ndarray, Dict[int, int], Dict[int, int]]:
    """
    Load all content-based artifacts needed for inference.

    Returns:
        embeddings    : np.ndarray [n_games × 384]
        game_id_to_idx: Dict[app_id → row_index]
        idx_to_game_id: Dict[row_index → app_id]  (inverse map)
    """
    embeddings = np.load(str(GAME_EMBEDDINGS_PATH)).astype(np.float32)
    with open(GAME_ID_TO_IDX_PATH, "rb") as f:
        game_id_to_idx: Dict[int, int] = pickle.load(f)
    idx_to_game_id: Dict[int, int] = {v: k for k, v in game_id_to_idx.items()}
    log.info(f"Content artifacts loaded: {embeddings.shape[0]:,} game embeddings.")
    return embeddings, game_id_to_idx, idx_to_game_id


class ExactIndex:
    """
    Exact inner-product search over the embeddings themselves.

    A FAISS flat index gives the same results but keeps its own copy of every
    vector, which does not fit in a 512 MB server.
    """

    def __init__(self, embeddings: np.ndarray):
        self.embeddings = embeddings
        self.ntotal = len(embeddings)

    def search(self, queries: np.ndarray, k: int):
        scores = queries @ self.embeddings.T
        top = np.argpartition(-scores, k - 1, axis=1)[:, :k]
        order = np.argsort(-np.take_along_axis(scores, top, axis=1), axis=1)
        top = np.take_along_axis(top, order, axis=1)
        return np.take_along_axis(scores, top, axis=1), top


def load_faiss_index():
    return ExactIndex(load_content_artifacts()[0])


# ─── Core similarity functions ────────────────────────────────────────────────

def get_game_embedding(
    game_id: int,
    game_id_to_idx: Dict[int, int],
    embeddings: np.ndarray,
) -> Optional[np.ndarray]:
    """
    Retrieve the embedding vector for a single game.

    Returns None if the game_id is not in the index.
    """
    idx = game_id_to_idx.get(game_id)
    if idx is None:
        return None
    return embeddings[idx].astype(np.float32)


def get_library_embedding(
    game_ids: List[int],
    game_id_to_idx: Dict[int, int],
    embeddings: np.ndarray,
    weights: Optional[List[float]] = None,
) -> Optional[np.ndarray]:
    """
    Compute a weighted centroid embedding for a list of game IDs.

    The centroid represents the "average taste profile" of a user's library.
    Using weights (e.g., playtime) emphasizes games the user spent more time on.

    Args:
        game_ids       : List of app_ids.
        game_id_to_idx : Mapping from app_id to embedding row.
        embeddings     : Full embedding matrix.
        weights        : Optional list of weights per game (e.g., normalized playtime).
                         If None, uniform weighting is used.

    Returns:
        L2-normalized centroid vector of shape [384], or None if no valid games.
    """
    valid_indices = []
    valid_weights = []

    for i, gid in enumerate(game_ids):
        idx = game_id_to_idx.get(gid)
        if idx is not None:
            valid_indices.append(idx)
            valid_weights.append(weights[i] if weights else 1.0)

    if not valid_indices:
        return None

    w = np.array(valid_weights, dtype=np.float32)
    w /= w.sum()  # normalize weights to sum to 1

    vecs = embeddings[valid_indices].astype(np.float32)  # [k × 384]
    centroid = (vecs * w[:, None]).sum(axis=0)            # weighted mean

    # L2-normalize so cosine similarity = dot product (FAISS inner product search)
    norm = np.linalg.norm(centroid)
    if norm > 0:
        centroid /= norm

    return centroid.astype(np.float32)


def find_similar_to_vector(
    query_vec: np.ndarray,
    index,
    idx_to_game_id: Dict[int, int],
    top_k: int,
    exclude_ids: Optional[Set[int]] = None,
) -> List[Tuple[int, float]]:
    """
    Search FAISS index with a query vector and return (app_id, score) pairs.

    Args:
        query_vec     : L2-normalized query vector [384].
        index         : FAISS index.
        idx_to_game_id: Inverse map from embedding row → app_id.
        top_k         : Desired number of results.
        exclude_ids   : Game IDs to skip (e.g., already owned).

    Returns:
        List of (app_id, similarity_score) sorted by score descending.
    """
    if exclude_ids is None:
        exclude_ids = set()

    # Retrieve more than needed to account for exclusions
    k_search = min(top_k + len(exclude_ids) + 20, index.ntotal)
    query = query_vec.reshape(1, -1)

    distances, indices = index.search(query, k_search)

    results = []
    for dist, raw_idx in zip(distances[0], indices[0]):
        if raw_idx < 0:
            continue
        game_id = idx_to_game_id.get(int(raw_idx))
        if game_id is None or game_id in exclude_ids:
            continue
        results.append((game_id, float(dist)))
        if len(results) >= top_k:
            break

    return results


def recommend_from_library(
    owned_game_ids: List[int],
    playtime_hours: Optional[List[float]],
    game_id_to_idx: Dict[int, int],
    idx_to_game_id: Dict[int, int],
    embeddings: np.ndarray,
    index,
    top_k: int = 50,
    exclude_owned: bool = True,
) -> List[Tuple[int, float]]:
    """
    Recommend games based on a user's full library (centroid approach).

    Args:
        owned_game_ids  : All game app_ids the user owns.
        playtime_hours  : Corresponding playtime in hours (same order as owned_game_ids).
                          Used as weights — more playtime → more influence on centroid.
        top_k           : Number of recommendations to return.
        exclude_owned   : If True, remove owned games from results.

    Returns:
        List of (app_id, cb_score) sorted by similarity descending.
    """
    # Weight by log1p(playtime) so casual ownership doesn't dominate
    weights = None
    if playtime_hours:
        weights = [float(np.log1p(max(h, 0))) for h in playtime_hours]
        # If all weights are 0 (no playtime data), fall back to uniform
        if sum(weights) == 0:
            weights = None

    query_vec = get_library_embedding(owned_game_ids, game_id_to_idx, embeddings, weights)
    if query_vec is None:
        log.warning("Could not build library embedding — no valid game IDs found.")
        return []

    exclude_ids = set(owned_game_ids) if exclude_owned else set()
    return find_similar_to_vector(query_vec, index, idx_to_game_id, top_k, exclude_ids)


def recommend_from_seeds(
    seed_game_ids: List[int],
    game_id_to_idx: Dict[int, int],
    idx_to_game_id: Dict[int, int],
    embeddings: np.ndarray,
    index,
    top_k: int = 20,
    exclude_ids: Optional[Set[int]] = None,
) -> Dict[int, List[Tuple[int, float]]]:
    """
    For each seed game, find the most similar games.

    This is used for explainability: "Because you played <seed>, we recommend..."
    Returns a dict mapping seed_game_id → [(similar_app_id, score), ...].

    Args:
        seed_game_ids : Specific anchor games (e.g., top 3 most-played).
        top_k         : Similar games per seed.
        exclude_ids   : Games to exclude from all results.
    """
    results: Dict[int, List[Tuple[int, float]]] = {}

    for seed_id in seed_game_ids:
        seed_vec = get_game_embedding(seed_id, game_id_to_idx, embeddings)
        if seed_vec is None:
            continue

        exc = (exclude_ids or set()) | {seed_id}
        similar = find_similar_to_vector(seed_vec, index, idx_to_game_id, top_k, exc)
        if similar:
            results[seed_id] = similar

    return results


def build_cb_score_map(
    recommendations: List[Tuple[int, float]],
) -> Dict[int, float]:
    """
    Convert a list of (app_id, raw_score) to a normalized [0, 1] score dict.

    FAISS inner product scores for L2-normalized vectors are in [-1, 1].
    We shift and scale to [0, 1] for clean combination with other models.
    """
    if not recommendations:
        return {}

    scores = np.array([s for _, s in recommendations], dtype=np.float32)
    # Clip to valid cosine similarity range
    scores = np.clip(scores, -1.0, 1.0)
    # Scale from [-1, 1] → [0, 1]
    scores = (scores + 1.0) / 2.0

    return {app_id: float(score) for (app_id, _), score in zip(recommendations, scores)}
