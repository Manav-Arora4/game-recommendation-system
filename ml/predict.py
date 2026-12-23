"""
Hybrid Recommender — Inference & Explanation Engine
=====================================================
The central class that orchestrates all three models at inference time.

Architecture:
  HybridRecommender
    ├── LightFM model         (collaborative filtering)
    ├── FAISS index           (content-based ANN search)
    ├── PopularityRanker      (popularity signal)
    ├── HybridRanker          (score fusion + MMR diversity)
    └── ExplanationGenerator  (why-this-was-recommended text)

Cold-start strategy:
  If a user has fewer than MIN_CF_INTERACTIONS games in the matrix,
  collaborative filtering cannot produce meaningful predictions.
  In this case:
    1. Use content-based recommendations from their known game IDs (or genre prefs).
    2. Blend with popularity scores for safe fallback.
    3. Skip CF entirely (or set cf_weight=0 for cold-start users).

Inference latency target: < 200ms after models are loaded into memory.
  - LightFM predict for 50K items: ~50ms on CPU
  - FAISS IVFFlat search: ~1ms
  - Score fusion + MMR: ~5ms
  - Redis cache hit: ~1ms
"""

import logging
import pickle
import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple

import numpy as np
import pandas as pd
from scipy import sparse

from ml.config import (
    COLLAB_DIR,
    CONTENT_DIR,
    EMBEDDING,
    GAME_ID_MAP_PATH,
    GAMES_FEATURES_PATH,
    HYBRID,
    LIGHTFM_MODEL_PATH,
    POPULARITY_SCORES_PATH,
    USER_ID_MAP_PATH,
    INTERACTION_MATRIX_PATH,
)
from ml.content_based import (
    build_cb_score_map,
    load_content_artifacts,
    ExactIndex,
    recommend_from_library,
    recommend_from_seeds,
)
from ml.neighbors import NEIGHBORS_PATH, Neighbors
from ml.ranking import HybridRanker, PopularityRanker, weighted_rating
from ml.tags import with_list_tags

log = logging.getLogger(__name__)

# A user needs at least this many interactions in the matrix to use CF
MIN_CF_INTERACTIONS = 3

# Games with fewer reviews than this stay searchable but are not recommended
MIN_REC_REVIEWS = 50

# The reviews behind the player-based table stop here. Newer games can only be
# matched by description, so every Nth pick is reserved for one of them.
PLAYER_DATA_END = "2023-01-01"
NEW_GAME_EVERY = 5


# ─── Data classes ─────────────────────────────────────────────────────────────

@dataclass
class UserContext:
    """
    All information we know about the requesting user.
    Populated from Steam API + DB before calling the recommender.
    """
    # Internal dataset user_id (None if new user not in training data)
    user_id: Optional[int] = None

    # Steam library: list of (app_id, playtime_hours) tuples
    owned_games: List[Tuple[int, float]] = field(default_factory=list)

    # Top N most-played games — used as seeds for explanation generation
    top_played_games: List[Tuple[int, float]] = field(default_factory=list)

    # Favorite genres/tags (from genre preference survey or inferred)
    favorite_tags: List[str] = field(default_factory=list)

    # Games explicitly marked as "not interested" by the user
    excluded_app_ids: Set[int] = field(default_factory=set)

    @property
    def owned_app_ids(self) -> List[int]:
        return [g[0] for g in self.owned_games]

    @property
    def owned_playtimes(self) -> List[float]:
        return [g[1] for g in self.owned_games]

    @property
    def is_cold_start(self) -> bool:
        """True if we have very few owned games to work with."""
        return len(self.owned_games) < MIN_CF_INTERACTIONS


@dataclass
class RecommendationResult:
    """A single recommendation with all scoring details and explanation."""
    app_id: int
    rank: int
    hybrid_score: float
    cf_score: float
    cb_score: float
    pop_score: float
    match_pct: float
    explanation: str
    explanation_type: str    # "cf", "cb", "pop", "cold_start", "genre"
    seed_game_id: Optional[int] = None   # Which game triggered this rec (for CB)


# ─── Explanation Generator ────────────────────────────────────────────────────

class ExplanationGenerator:
    """
    Generates human-readable explanations for each recommendation.

    Chooses the most relevant explanation template based on which signal
    was strongest for that recommendation.

    Template categories:
      - CF (collaborative): "Players who loved X also play this"
      - CB (content-based): "Similar to X — shares genres/mechanics"
      - Popularity: "Highly rated in your favorite genres"
      - Genre match: "Matches your taste in [RPG, Strategy, ...]"
      - Cold-start: "Trending and well-reviewed — explore something new"
    """

    # Player-based templates: the seed is the owned game that contributed most
    CF_TEMPLATES = [
        "People who liked {seed} also liked this",
        "Popular with players who enjoyed {seed}",
    ]

    # CB-based templates (content/tag similarity signal)
    CB_TEMPLATES = [
        "Similar to {seed} — shares {tag1} and {tag2} gameplay",
        "Matches your interest in {tag1} games",
        "More {tag1}, like {seed}",
        "Same mechanics and genre as {seed}",
        "Close to {seed} in its {tag1} play",
    ]

    # Popularity-based templates
    POP_TEMPLATES = [
        "One of the highest-rated games in {tag1}",
        "Critically acclaimed with {positive_ratio}% positive reviews",
        "A must-play in the {tag1} genre with {review_count}+ reviews",
        "Beloved by the gaming community — {positive_ratio}% positive",
    ]

    # Cold-start / genre-based templates
    COLD_TEMPLATES = [
        "Highly rated and matches your interest in {tag1}",
        "Trending and top-rated in {tag1}",
        "A great starting point in {tag1} — loved by newcomers and veterans",
        "Excellent entry in {tag1} with {positive_ratio}% positive reviews",
    ]

    def __init__(self, games_df: pd.DataFrame):
        """
        Args:
            games_df: Full games DataFrame with title, tags, positive_ratio, user_reviews.
        """
        self._games = games_df.set_index("app_id")
        self._rng = np.random.default_rng(42)

    def _game_title(self, app_id: int) -> str:
        try:
            return str(self._games.loc[app_id, "title"])
        except KeyError:
            return f"Game #{app_id}"

    def _top_tags(self, app_id: int, n: int = 2) -> List[str]:
        try:
            tags = self._games.loc[app_id, "tags"]
            return tags[:n] if isinstance(tags, list) else []
        except KeyError:
            return []

    def _positive_ratio(self, app_id: int) -> str:
        try:
            val = self._games.loc[app_id, "positive_ratio"]
            return f"{int(val)}" if not pd.isna(val) else "N/A"
        except KeyError:
            return "N/A"

    def _review_count(self, app_id: int) -> str:
        try:
            val = self._games.loc[app_id, "user_reviews"]
            if pd.isna(val):
                return "many"
            if val >= 1_000_000:
                return f"{val/1_000_000:.1f}M"
            if val >= 1_000:
                return f"{int(val/1000)}K"
            return str(int(val))
        except KeyError:
            return "many"

    def generate(
        self,
        rec_app_id: int,
        cf_score: float,
        cb_score: float,
        pop_score: float,
        seed_game_id: Optional[int],
        user_context: "UserContext",
        top_played_titles: Optional[List[Tuple[int, float]]] = None,
    ) -> Tuple[str, str]:
        """
        Generate the best explanation for a recommendation.

        Returns:
            (explanation_text, explanation_type)
        """
        tags = self._top_tags(rec_app_id, n=2)
        tag1 = tags[0] if tags else "this genre"
        tag2 = tags[1] if len(tags) > 1 else tag1

        pos_ratio = self._positive_ratio(rec_app_id)
        review_count = self._review_count(rec_app_id)

        # Determine which signal was most influential. Nearly every candidate is
        # fairly popular, so popularity only explains a pick nothing else found.
        if cf_score <= 0 and cb_score <= 0:
            dominant = "pop"
        else:
            dominant = "cf" if cf_score > 0 else "cb"

        # Cold-start path
        if dominant == "pop":
            template = self._rng.choice(self.COLD_TEMPLATES)
            text = template.format(
                tag1=tag1,
                positive_ratio=pos_ratio,
                review_count=review_count,
            )
            return text, "pop"

        seed_title = self._game_title(seed_game_id) if seed_game_id else None

        if dominant == "cf" and seed_title:
            template = self._rng.choice(self.CF_TEMPLATES)
            return template.format(seed=seed_title), "cf"

        if dominant == "cb" and seed_title:
            template = self._rng.choice(self.CB_TEMPLATES)
            text = template.format(
                seed=seed_title,
                tag1=tag1,
                tag2=tag2,
            )
            return text, "cb"

        # Fallback to genre explanation
        user_fav = user_context.favorite_tags[0] if user_context.favorite_tags else tag1
        return f"Matches your interest in {user_fav} games", "genre"


# ─── Main Recommender Class ───────────────────────────────────────────────────

class HybridRecommender:
    """
    Production inference class for the hybrid recommendation system.

    Load once at application startup (FastAPI lifespan), then call recommend()
    for each request. All heavy objects are held in memory.

    Example:
        rec = HybridRecommender()
        rec.load()
        results = rec.recommend(user_context, n=20)
    """

    def __init__(
        self,
        cf_weight: float = HYBRID.cf_weight,
        cb_weight: float = HYBRID.cb_weight,
        pop_weight: float = HYBRID.pop_weight,
        diversity_factor: float = HYBRID.diversity_factor,
    ):
        self.cf_weight = cf_weight
        self.cb_weight = cb_weight
        self.pop_weight = pop_weight
        self.diversity_factor = diversity_factor

        # Will be populated by load()
        self._lightfm_model = None
        self._item_features = None
        self._interaction_matrix: Optional[sparse.csr_matrix] = None
        self._user_id_map: Optional[Dict[int, int]] = None    # steam_dataset_user_id → row
        self._game_id_map: Optional[Dict[int, int]] = None    # app_id → col
        self._idx_to_game_id: Optional[Dict[int, int]] = None # col → app_id
        self._embeddings: Optional[np.ndarray] = None
        self._game_id_to_embed_idx: Optional[Dict[int, int]] = None
        self._embed_idx_to_game_id: Optional[Dict[int, int]] = None
        self._faiss_index = None
        self._games_df: Optional[pd.DataFrame] = None
        self._popularity_ranker: Optional[PopularityRanker] = None
        self._hybrid_ranker: Optional[HybridRanker] = None
        self._explanation_gen: Optional[ExplanationGenerator] = None
        self._neighbors: Optional[Neighbors] = None
        self._loaded = False

    def load(self) -> None:
        """
        Load all model artifacts into memory.
        Call this ONCE at application startup.
        """
        t0 = time.time()
        log.info("Loading HybridRecommender artifacts ...")
        try:
            # 1. Collaborative filtering
            # Only useful with the interaction matrix, so otherwise leave it on disk
            if INTERACTION_MATRIX_PATH.exists():
                from ml.collaborative import load_collaborative_model
                self._lightfm_model, self._item_features = load_collaborative_model()

            if NEIGHBORS_PATH.exists():
                self._neighbors = Neighbors(NEIGHBORS_PATH)

            # 2. ID maps
            if USER_ID_MAP_PATH.exists():
                with open(USER_ID_MAP_PATH, "rb") as f:
                    self._user_id_map = pickle.load(f)
            else:
                self._user_id_map = {}

            with open(GAME_ID_MAP_PATH, "rb") as f:
                self._game_id_map = pickle.load(f)
            self._idx_to_game_id = {v: k for k, v in self._game_id_map.items()}

            # 3. Interaction matrix (for cold-start detection)
            if INTERACTION_MATRIX_PATH.exists():
                self._interaction_matrix = sparse.load_npz(str(INTERACTION_MATRIX_PATH))
            else:
                self._interaction_matrix = None

            # 4. Content-based artifacts
            (
                self._embeddings,
                self._game_id_to_embed_idx,
                self._embed_idx_to_game_id,
            ) = load_content_artifacts()
            self._faiss_index = ExactIndex(self._embeddings)

            # 5. Games DataFrame
            self._games_df = with_list_tags(pd.read_parquet(str(GAMES_FEATURES_PATH)))
            # The long text was only needed to build the embeddings
            if "description" in self._games_df:
                self._games_df["description"] = self._games_df["description"].str.slice(0, 200)

            # 6. Popularity + Hybrid rankers
            self._popularity_ranker = PopularityRanker()
            self._popularity_ranker.load()

            self._hybrid_ranker = HybridRanker(
                self._popularity_ranker,
                cf_weight=self.cf_weight,
                cb_weight=self.cb_weight,
                pop_weight=self.pop_weight,
                diversity_factor=self.diversity_factor,
            )

            # 7. Explanation generator
            self._explanation_gen = ExplanationGenerator(self._games_df)

            self._loaded = True
            elapsed = time.time() - t0
            log.info(f"HybridRecommender ready in {elapsed:.2f}s")
        except Exception as e:
            log.warning(f"Full model artifacts missing ({e}). Building lightweight fallback recommender...")
            self._load_fallback()

    def _load_fallback(self) -> None:
        import faiss
        from pathlib import Path
        from sklearn.feature_extraction.text import TfidfVectorizer

        t0 = time.time()
        catalog_path = Path("models") / "games_catalog.parquet"
        if catalog_path.exists():
            df = with_list_tags(pd.read_parquet(catalog_path))
        elif Path("data/games.csv").exists():
            df = pd.read_csv("data/games.csv")
        else:
            df = pd.DataFrame([
                {"app_id": 730, "title": "Counter-Strike 2", "rating": "Very Positive", "positive_ratio": 88.0, "price_final": 0.0, "user_reviews": 7500000, "tags": ["FPS", "Multiplayer", "Shooter"]},
                {"app_id": 570, "title": "Dota 2", "rating": "Very Positive", "positive_ratio": 82.0, "price_final": 0.0, "user_reviews": 2100000, "tags": ["MOBA", "Strategy", "Multiplayer"]},
                {"app_id": 1091500, "title": "Cyberpunk 2077", "rating": "Very Positive", "positive_ratio": 83.0, "price_final": 59.99, "user_reviews": 650000, "tags": ["RPG", "Open World", "Sci-Fi"]},
                {"app_id": 1245620, "title": "ELDEN RING", "rating": "Very Positive", "positive_ratio": 92.0, "price_final": 59.99, "user_reviews": 600000, "tags": ["Souls-like", "RPG", "Open World"]},
                {"app_id": 1086940, "title": "Baldur's Gate 3", "rating": "Overwhelmingly Positive", "positive_ratio": 96.0, "price_final": 59.99, "user_reviews": 550000, "tags": ["RPG", "Turn-Based", "Story Rich"]},
            ])

        # Ensure essential columns exist
        if "tags" not in df.columns:
            df["tags"] = [["Action", "Indie"]] * len(df)
        if "user_reviews" not in df.columns:
            df["user_reviews"] = 1000
        if "positive_ratio" not in df.columns:
            df["positive_ratio"] = 85.0

        self._games_df = df
        self._game_id_map = {int(row["app_id"]): idx for idx, row in df.iterrows()}
        self._idx_to_game_id = {idx: aid for aid, idx in self._game_id_map.items()}
        self._game_id_to_embed_idx = self._game_id_map
        self._embed_idx_to_game_id = self._idx_to_game_id
        self._user_id_map = {}
        self._interaction_matrix = None

        # Build TF-IDF vectors
        tags_str = df["title"].fillna("").astype(str) + " " + df["tags"].apply(lambda t: " ".join(t) if isinstance(t, list) else str(t))
        vec = TfidfVectorizer(max_features=64, stop_words="english")
        embeds = vec.fit_transform(tags_str).toarray().astype(np.float32)
        faiss.normalize_L2(embeds)
        self._embeddings = embeds

        # Build FAISS index
        index = faiss.IndexFlatIP(64)
        index.add(embeds)
        self._faiss_index = index

        # Popularity Ranker
        self._popularity_ranker = PopularityRanker()
        self._popularity_ranker._games_df = df
        self._popularity_ranker._scores = dict(zip(df["app_id"], df["positive_ratio"] / 100.0))
        self._popularity_ranker._loaded = True

        self._hybrid_ranker = HybridRanker(
            self._popularity_ranker,
            cf_weight=0.0,
            cb_weight=0.7,
            pop_weight=0.3,
            diversity_factor=self.diversity_factor,
        )
        self._explanation_gen = ExplanationGenerator(self._games_df)
        self._loaded = True
        elapsed = time.time() - t0
        log.info(f"Fallback recommender loaded with {len(df)} games in {elapsed:.2f}s")

    def recommend(
        self,
        user_context: UserContext,
        n: int = HYBRID.top_n,
        offset: int = 0,
    ) -> List[RecommendationResult]:
        """
        Generate n personalized recommendations for a user.

        Args:
            user_context: All known information about the user.
            n           : Number of recommendations to return.

        Returns:
            List of RecommendationResult, sorted by rank.
        """
        assert self._loaded, "Call load() before recommend()"
        t0 = time.time()

        excluded = user_context.excluded_app_ids | set(user_context.owned_app_ids)

        # ── Step 1: Games liked by people who liked the same things ──────────
        cf_scores: Dict[int, float] = {}
        if self._neighbors is not None:
            cf_scores = self._neighbors.scores_for(user_context.owned_games)
            cf_scores = {k: v for k, v in cf_scores.items() if k not in excluded and k in self._game_id_to_embed_idx}
        cf_available = bool(cf_scores)

        # ── Step 2: Get CB candidates ─────────────────────────────────────────
        cb_recs = recommend_from_library(
            owned_game_ids=user_context.owned_app_ids,
            playtime_hours=user_context.owned_playtimes,
            game_id_to_idx=self._game_id_to_embed_idx,
            idx_to_game_id=self._embed_idx_to_game_id,
            embeddings=self._embeddings,
            index=self._faiss_index,
            top_k=200,
            exclude_owned=True,
        )
        cb_scores = build_cb_score_map(cb_recs)
        # Remove excluded games
        cb_scores = {k: v for k, v in cb_scores.items() if k not in excluded}

        # ── Step 3: Merge candidate pools ────────────────────────────────────
        all_candidates = list(set(cf_scores.keys()) | set(cb_scores.keys()))

        reviews = self._games_df.loc[self._games_df["app_id"].isin(all_candidates), ["app_id", "user_reviews"]]
        reviewed = set(reviews.loc[reviews["user_reviews"] >= MIN_REC_REVIEWS, "app_id"])
        all_candidates = [a for a in all_candidates if a in reviewed]

        # If no candidates found at all (brand new user with no owned games)
        if not all_candidates:
            return self._popularity_fallback(n, excluded, offset=offset)

        # ── Step 4: Hybrid ranking ────────────────────────────────────────────
        # Adjust weights if CF is unavailable (cold-start)
        if not cf_available:
            log.info("Cold-start user — using CB+Pop only")
            ranker = HybridRanker(
                self._popularity_ranker,
                cf_weight=0.0,
                cb_weight=0.7,
                pop_weight=0.3,
                diversity_factor=self.diversity_factor,
            )
        else:
            ranker = self._hybrid_ranker

        ranked = ranker.rank(
            candidate_app_ids=all_candidates,
            cf_scores=cf_scores,
            cb_scores=cb_scores,
            top_n=n + offset,
            apply_diversity=True,
            games_df=self._games_df,
        )

        if cf_available:
            ranked = self._add_new_games(ranked, all_candidates, cb_scores, n + offset)

        # ── Step 5: Build explanations ────────────────────────────────────────
        # Find seed games: the top 3 most-played games that appear in CB seeds
        seed_game_ids = [g[0] for g in user_context.top_played_games[:3]]
        seed_rec_map: Dict[int, int] = {}   # rec_app_id → seed_app_id

        if seed_game_ids and self._game_id_to_embed_idx:
            seed_neighbors = recommend_from_seeds(
                seed_game_ids=seed_game_ids,
                game_id_to_idx=self._game_id_to_embed_idx,
                idx_to_game_id=self._embed_idx_to_game_id,
                embeddings=self._embeddings,
                index=self._faiss_index,
                top_k=30,
                exclude_ids=excluded,
            )
            for seed_id, neighbors in seed_neighbors.items():
                for (rec_id, _) in neighbors:
                    if rec_id not in seed_rec_map:
                        seed_rec_map[rec_id] = seed_id

        results = []
        for item in ranked[offset : offset + n]:
            app_id = item["app_id"]
            seed_id = seed_rec_map.get(app_id) or (seed_game_ids[0] if seed_game_ids else None)
            if item["cf_score"] > 0:
                seed_id = self._neighbors.strongest_source(app_id, user_context.owned_games) or seed_id

            explanation, exp_type = self._explanation_gen.generate(
                rec_app_id=app_id,
                cf_score=item["cf_score"],
                cb_score=item["cb_score"],
                pop_score=item["pop_score"],
                seed_game_id=seed_id,
                user_context=user_context,
            )

            results.append(RecommendationResult(
                app_id=app_id,
                rank=item["rank"],
                hybrid_score=item["hybrid_score"],
                cf_score=item["cf_score"],
                cb_score=item["cb_score"],
                pop_score=item["pop_score"],
                match_pct=item["match_pct"],
                explanation=explanation,
                explanation_type=exp_type,
                seed_game_id=seed_id,
            ))

        elapsed_ms = (time.time() - t0) * 1000
        log.info(f"recommend() completed in {elapsed_ms:.1f}ms for {len(results)} recs (offset={offset})")
        return results

    def _add_new_games(self, ranked: List[Dict], candidates: List[int], cb_scores: Dict[int, float], n: int) -> List[Dict]:
        """Give every NEW_GAME_EVERY-th place to a game too new for the player data."""
        games = self._games_df
        new = games.loc[
            games["app_id"].isin(candidates) & (games["date_release"].astype(str) >= PLAYER_DATA_END), "app_id"
        ].tolist()
        by_content = HybridRanker(self._popularity_ranker, 0.0, 0.7, 0.3, self.diversity_factor)
        fresh = by_content.rank(new, {}, cb_scores, top_n=n, games_df=games)

        fresh_ids = {item["app_id"] for item in fresh}
        rest = iter(item for item in ranked if item["app_id"] not in fresh_ids)
        fresh_iter = iter(fresh)
        merged: List[Dict] = []
        while len(merged) < n:
            reserved = NEW_GAME_EVERY and (len(merged) + 1) % NEW_GAME_EVERY == 0
            item = next(fresh_iter if reserved else rest, None) or next(rest if reserved else fresh_iter, None)
            if item is None:
                break
            merged.append({**item, "rank": len(merged) + 1})
        return merged

    def _popularity_fallback(
        self,
        n: int,
        excluded: Set[int],
        offset: int = 0,
    ) -> List[RecommendationResult]:
        """
        Pure popularity-based fallback for users with no library data.
        Returns the top-N games by popularity score starting at offset.
        """
        log.info("No owned games — returning popular, well-reviewed games.")
        games = self._games_df
        games = games[(games["user_reviews"] >= 5000) & ~games["app_id"].isin(excluded)]
        scores = (weighted_rating(games) / 100.0).sort_values(ascending=False)
        top = [(int(games.at[i, "app_id"]), float(s)) for i, s in scores.iloc[offset : offset + n].items()]

        results = []
        for rank, (app_id, pop_score) in enumerate(top, start=1):
            tags = []
            try:
                row = self._games_df[self._games_df["app_id"] == app_id].iloc[0]
                tags = row.get("tags", []) or []
            except IndexError:
                pass

            tag1 = tags[0] if tags else "gaming"
            results.append(RecommendationResult(
                app_id=app_id,
                rank=rank,
                hybrid_score=pop_score,
                cf_score=0.0,
                cb_score=0.0,
                pop_score=pop_score,
                match_pct=round(pop_score * 100, 1),
                explanation=f"Top-rated in {tag1} — explore something new",
                explanation_type="cold_start",
                seed_game_id=None,
            ))
        return results

    def get_similar_games(
        self,
        app_id: int,
        top_k: int = 10,
        exclude_ids: Optional[Set[int]] = None,
    ) -> List[Dict]:
        """
        Find games similar to a specific game (for game detail page).

        Returns list of {app_id, similarity_score} dicts.
        """
        assert self._loaded, "Call load() before get_similar_games()"

        from ml.content_based import find_similar_to_vector, get_game_embedding

        vec = get_game_embedding(app_id, self._game_id_to_embed_idx, self._embeddings)
        if vec is None:
            return []

        exc = (exclude_ids or set()) | {app_id}
        similar = find_similar_to_vector(
            vec, self._faiss_index, self._embed_idx_to_game_id, top_k, exc
        )
        return [{"app_id": gid, "similarity_score": round(score, 4)} for gid, score in similar]
