"""
Popularity & Hybrid Ranking
=============================
Two responsibilities:

1. PopularityRanker
   Loads the pre-computed popularity scores (from preprocessing.py) and provides
   a normalized score per game. Used as the third signal in the hybrid model.

2. HybridRanker
   Assembles the final recommendation list by combining:
     - Collaborative Filtering score (CF)
     - Content-Based score (CB)
     - Popularity score (Pop)
   into a single weighted score, then applies diversity re-ranking.

Diversity re-ranking:
   Pure score-based ranking often returns 20 games from the same genre.
   We apply Maximal Marginal Relevance (MMR) — a standard technique from
   information retrieval — to balance relevance and diversity.

   MMR iteratively selects the next item that maximizes:
       λ * relevance_score  −  (1 − λ) * max_similarity_to_already_selected

   where λ = (1 - diversity_factor) and similarity is measured in tag-space.
"""

import logging
from typing import Dict, List, Optional, Set, Tuple

import numpy as np
import pandas as pd

from ml.config import (
    GAMES_FEATURES_PATH,
    GAME_ID_MAP_PATH,
    HYBRID,
    POPULARITY_SCORES_PATH,
)

log = logging.getLogger(__name__)


# ─── Popularity Ranker ────────────────────────────────────────────────────────

def weighted_rating(games: pd.DataFrame, prior_reviews: int = 500, prior: float = 70.0) -> pd.Series:
    """
    Positive-review percentage, pulled towards an average when there are few reviews,
    so that 20 out of 20 does not outrank 95% of 500,000.
    """
    n = games["user_reviews"].fillna(0).astype(float)
    return (games["positive_ratio"].fillna(0).astype(float) * n + prior * prior_reviews) / (n + prior_reviews)


class PopularityRanker:
    """
    Loads pre-computed popularity scores and serves them by app_id.

    Popularity score = weighted combination of:
      - positive review ratio
      - log(review count)
      - recency (years since release)
      - playtime proxy

    All normalized to [0, 1]. See ml/preprocessing.py for exact computation.
    """

    def __init__(self):
        self._scores: Optional[np.ndarray] = None
        self._game_id_to_pop_idx: Optional[Dict[int, int]] = None
        self._loaded = False

    def load(self) -> None:
        """Load popularity scores and game-to-index mapping from disk."""
        import pickle

        self._scores = np.load(str(POPULARITY_SCORES_PATH)).astype(np.float32)

        # The popularity scores array is indexed by the same game ordering as
        # the games_features.parquet file. We need to map app_id → array index.
        games = pd.read_parquet(str(GAMES_FEATURES_PATH), columns=["app_id"])
        self._game_id_to_pop_idx = {
            int(app_id): idx
            for idx, app_id in enumerate(games["app_id"].values)
        }
        self._loaded = True
        log.info(f"PopularityRanker loaded: {len(self._game_id_to_pop_idx):,} games.")

    def score(self, app_id: int) -> float:
        """Return the popularity score [0, 1] for a game. 0.0 if unknown."""
        if not self._loaded:
            self.load()
        if hasattr(self, "_scores") and isinstance(self._scores, dict):
            return float(self._scores.get(app_id, 0.0))
        if getattr(self, "_game_id_to_pop_idx", None) is None:
            return 0.0
        idx = self._game_id_to_pop_idx.get(app_id)
        if idx is None:
            return 0.0
        return float(self._scores[idx])

    def score_batch(self, app_ids: List[int]) -> np.ndarray:
        """Return popularity scores for a list of app_ids."""
        if not self._loaded:
            self.load()
        scores = np.array([self.score(aid) for aid in app_ids], dtype=np.float32)
        return scores


# ─── Hybrid Ranker ────────────────────────────────────────────────────────────

class HybridRanker:
    """
    Combines CF, CB, and Popularity scores into a final ranked list.

    Usage:
        ranker = HybridRanker(popularity_ranker)
        results = ranker.rank(
            candidate_app_ids=[...],
            cf_scores={app_id: float, ...},
            cb_scores={app_id: float, ...},
            games_df=games_df,
        )
    """

    def __init__(
        self,
        popularity_ranker: PopularityRanker,
        cf_weight: float = HYBRID.cf_weight,
        cb_weight: float = HYBRID.cb_weight,
        pop_weight: float = HYBRID.pop_weight,
        diversity_factor: float = HYBRID.diversity_factor,
    ):
        assert abs(cf_weight + cb_weight + pop_weight - 1.0) < 1e-5, \
            "Weights must sum to 1.0"
        self.pop = popularity_ranker
        self.cf_weight = cf_weight
        self.cb_weight = cb_weight
        self.pop_weight = pop_weight
        self.diversity_factor = diversity_factor

    def _normalize_scores(self, scores: Dict[int, float]) -> Dict[int, float]:
        """Min-max normalize a score dict to [0, 1]."""
        if not scores:
            return {}
        vals = np.array(list(scores.values()), dtype=np.float32)
        mn, mx = vals.min(), vals.max()
        if mx == mn:
            return {k: 0.5 for k in scores}
        return {k: float((v - mn) / (mx - mn)) for k, v in scores.items()}

    def compute_hybrid_scores(
        self,
        candidate_app_ids: List[int],
        cf_scores: Dict[int, float],
        cb_scores: Dict[int, float],
    ) -> Dict[int, Dict[str, float]]:
        """
        Compute the hybrid score for each candidate game.

        Returns a dict: app_id → {
            "hybrid_score": float,
            "cf_score": float,
            "cb_score": float,
            "pop_score": float,
        }
        """
        # Normalize each signal independently before combining
        cf_norm = self._normalize_scores(cf_scores)
        cb_norm = self._normalize_scores(cb_scores)

        results = {}
        for app_id in candidate_app_ids:
            cf = cf_norm.get(app_id, 0.0)
            cb = cb_norm.get(app_id, 0.0)
            pop = self.pop.score(app_id)

            hybrid = (
                self.cf_weight * cf
                + self.cb_weight * cb
                + self.pop_weight * pop
            )

            results[app_id] = {
                "hybrid_score": float(hybrid),
                "cf_score": float(cf),
                "cb_score": float(cb),
                "pop_score": float(pop),
            }

        return results

    def rank(
        self,
        candidate_app_ids: List[int],
        cf_scores: Dict[int, float],
        cb_scores: Dict[int, float],
        top_n: int = HYBRID.top_n,
        apply_diversity: bool = True,
        games_df: Optional[pd.DataFrame] = None,
    ) -> List[Dict]:
        """
        Produce the final ranked recommendation list.

        Args:
            candidate_app_ids : Pool of game IDs to rank.
            cf_scores         : CF model scores {app_id: score}.
            cb_scores         : CB model scores {app_id: score}.
            top_n             : Final number of results to return.
            apply_diversity   : Whether to apply MMR diversity re-ranking.
            games_df          : Games DataFrame (needed for MMR tag diversity).

        Returns:
            List of dicts sorted by final score, each containing:
            {app_id, hybrid_score, cf_score, cb_score, pop_score, rank}
        """
        if not candidate_app_ids:
            return []

        # Compute hybrid scores
        scored = self.compute_hybrid_scores(candidate_app_ids, cf_scores, cb_scores)

        # Sort by hybrid score
        sorted_items = sorted(
            scored.items(),
            key=lambda x: x[1]["hybrid_score"],
            reverse=True,
        )

        # Apply MMR diversity re-ranking if requested and games_df provided
        if apply_diversity and self.diversity_factor > 0 and games_df is not None:
            sorted_items = self._mmr_rerank(sorted_items, games_df, top_n)
        else:
            sorted_items = sorted_items[:top_n]

        # Build output
        output = []
        for rank, (app_id, scores) in enumerate(sorted_items, start=1):
            output.append({
                "app_id": app_id,
                "rank": rank,
                "hybrid_score": round(scores["hybrid_score"], 4),
                "cf_score": round(scores["cf_score"], 4),
                "cb_score": round(scores["cb_score"], 4),
                "pop_score": round(scores["pop_score"], 4),
                # Estimated match percentage for UI display
                "match_pct": round(scores["hybrid_score"] * 100, 1),
            })

        return output

    def _mmr_rerank(
        self,
        scored_items: List[Tuple[int, Dict]],
        games_df: pd.DataFrame,
        top_n: int,
    ) -> List[Tuple[int, Dict]]:
        """
        Maximal Marginal Relevance (MMR) diversity re-ranking.

        Iteratively selects the next item that best balances:
          - Relevance: hybrid_score (higher = more relevant)
          - Diversity: dissimilarity from already selected items

        Diversity is measured via Jaccard distance on game tag sets.
        λ = (1 - diversity_factor): λ=1 → pure relevance, λ=0 → pure diversity.

        Reference: Carbonell & Goldstein, 1998 — "The use of MMR, diversity-based
        reranking for reordering documents and producing summaries."
        """
        lam = 1.0 - self.diversity_factor  # relevance weight

        # Build tag sets per game for Jaccard similarity
        app_id_to_tags: Dict[int, Set[str]] = {}
        game_id_set = set(item[0] for item in scored_items)

        for _, row in games_df[games_df["app_id"].isin(game_id_set)].iterrows():
            tags = row.get("tags", [])
            if isinstance(tags, list):
                app_id_to_tags[int(row["app_id"])] = set(tags)
            else:
                app_id_to_tags[int(row["app_id"])] = set()

        def jaccard_sim(a: Set[str], b: Set[str]) -> float:
            if not a and not b:
                return 1.0
            if not a or not b:
                return 0.0
            return len(a & b) / len(a | b)

        # MMR loop
        remaining = list(scored_items)
        selected: List[Tuple[int, Dict]] = []
        selected_tags: List[Set[str]] = []

        while remaining and len(selected) < top_n:
            best_idx = None
            best_mmr = -np.inf

            for i, (app_id, scores) in enumerate(remaining):
                relevance = scores["hybrid_score"]
                tags_i = app_id_to_tags.get(app_id, set())

                # Max similarity to any already-selected game
                if selected_tags:
                    max_sim = max(jaccard_sim(tags_i, t) for t in selected_tags)
                else:
                    max_sim = 0.0

                mmr_score = lam * relevance - (1.0 - lam) * max_sim

                if mmr_score > best_mmr:
                    best_mmr = mmr_score
                    best_idx = i

            if best_idx is None:
                break

            chosen = remaining.pop(best_idx)
            selected.append(chosen)
            selected_tags.append(app_id_to_tags.get(chosen[0], set()))

        return selected
