"""
ML Configuration
================
Central configuration built from actual schema discovery.

Discovered schema (run scripts/discover_schema.py to reproduce):

  games.csv           PK=app_id (50,872 games, 13 cols, 0 nulls)
  users.csv           PK=user_id (14,306,064 users, products/reviews counts)
  recommendations.csv PK=review_id (41M rows, FK app_id->games, FK user_id->users)
                      (user_id, app_id) is unique — no duplicate reviews
                      ~84.6% is_recommended=True
                      hours range 0-999.9, median=100.2
  games_metadata.json PK=app_id, 100% coverage of games.csv
                      441 unique tags, ~20% empty descriptions, ~2.4% empty tags

All paths are relative from the project root.
"""

from pathlib import Path
from dataclasses import dataclass, field
from typing import Optional

# ─── Project Root & Data (relative paths) ────────────────────────────────────

ROOT_DIR = Path(".")             # Relative — always run from project root
DATA_DIR = Path("data")          # As required: DATA_DIR = Path("data")
MODELS_DIR = Path("models")
ML_DIR = Path("ml")

# ─── Data Paths ──────────────────────────────────────────────────────────────

GAMES_CSV            = DATA_DIR / "games.csv"
USERS_CSV            = DATA_DIR / "users.csv"
RECOMMENDATIONS_CSV  = DATA_DIR / "recommendations.csv"
GAMES_METADATA_JSON  = DATA_DIR / "games_metadata.json"

# ─── Preprocessed Artifacts ──────────────────────────────────────────────────

PREPROCESSED_DIR         = MODELS_DIR / "preprocessed"
INTERACTION_MATRIX_PATH  = PREPROCESSED_DIR / "interaction_matrix.npz"
USER_ID_MAP_PATH         = PREPROCESSED_DIR / "user_id_map.pkl"
GAME_ID_MAP_PATH         = PREPROCESSED_DIR / "game_id_map.pkl"
GAMES_FEATURES_PATH      = PREPROCESSED_DIR / "games_features.parquet"
POPULARITY_SCORES_PATH   = PREPROCESSED_DIR / "popularity_scores.npy"

# ─── Content-Based Artifacts ─────────────────────────────────────────────────

CONTENT_DIR          = MODELS_DIR / "content"
GAME_EMBEDDINGS_PATH = CONTENT_DIR / "game_embeddings.npy"
FAISS_INDEX_PATH     = CONTENT_DIR / "faiss_index.bin"
GAME_ID_TO_IDX_PATH  = CONTENT_DIR / "game_id_to_idx.pkl"

# ─── Collaborative Filtering Artifacts ───────────────────────────────────────

COLLAB_DIR           = MODELS_DIR / "collaborative"
LIGHTFM_MODEL_PATH   = COLLAB_DIR / "lightfm_model.pkl"
LIGHTFM_DATASET_PATH = COLLAB_DIR / "lightfm_dataset.pkl"

# ─── Hybrid Artifacts ─────────────────────────────────────────────────────────

HYBRID_DIR           = MODELS_DIR / "hybrid"
HYBRID_CONFIG_PATH   = HYBRID_DIR / "hybrid_config.json"


# ─── Discovered Schema Constants ─────────────────────────────────────────────
# These are facts derived from schema discovery — do NOT change without re-running
# scripts/discover_schema.py

class Schema:
    """Confirmed schema facts from discover_schema.py."""

    # games.csv
    GAMES_PK            = "app_id"
    GAMES_COLS          = ["app_id", "title", "date_release", "win", "mac", "linux",
                           "rating", "positive_ratio", "user_reviews", "price_final",
                           "price_original", "discount", "steam_deck"]
    RATING_CATEGORIES   = ["Overwhelmingly Positive", "Very Positive", "Mostly Positive",
                           "Positive", "Mixed", "Mostly Negative", "Negative",
                           "Overwhelmingly Negative"]

    # users.csv — summary stats only, not per-game records
    USERS_PK            = "user_id"
    USERS_COLS          = ["user_id", "products", "reviews"]
    # products = count of owned games, reviews = count of reviews written

    # recommendations.csv — the interaction table
    RECS_PK             = "review_id"
    RECS_COLS           = ["app_id", "helpful", "funny", "date", "is_recommended",
                           "hours", "user_id", "review_id"]
    RECS_FK_GAME        = "app_id"    # -> games.app_id (100% integrity)
    RECS_FK_USER        = "user_id"   # -> users.user_id (100% integrity in sample)
    # Key fact: (user_id, app_id) is UNIQUE — one review per user per game
    RECS_IS_UNIQUE_PAIR = True
    HOURS_MAX_CAP       = 999.9       # hours are capped at 999.9 in the dataset
    PCT_RECOMMENDED     = 0.846       # 84.6% of reviews are positive

    # games_metadata.json
    META_PK             = "app_id"    # 100% match with games.app_id
    META_COVERAGE       = 1.0         # All 50,872 games have metadata records
    UNIQUE_TAGS         = 441         # Total unique tag vocabulary
    PCT_EMPTY_DESC      = 0.204       # 20.4% have empty description
    PCT_EMPTY_TAGS      = 0.024       # 2.4% have no tags at all


# ─── Config Dataclasses ───────────────────────────────────────────────────────

@dataclass
class PreprocessingConfig:
    """
    Configuration for the data preprocessing pipeline.

    Key schema-informed decisions:
    - No deduplication needed: (user_id, app_id) is confirmed unique
    - hours=0 is rare (0.004% of data) — treat as "light engagement" (0.5 weight)
    - hours capped at 999.9 — log1p handles this gracefully
    - We use recommendations.csv as the ONLY interaction source
      (users.csv only has aggregate counts, not per-game data)
    """
    chunk_size: int = 500_000          # Rows per chunk (500k ≈ 40 MB in memory)
    min_user_interactions: int = 3     # Minimum reviews to include a user
    min_game_reviews: int = 10         # Minimum reviews to include a game
    user_sample_fraction: Optional[float] = None   # None = full dataset
    random_seed: int = 42

    # Schema-specific: hours=0 means pre-2009 review, assign light weight
    zero_hours_weight: float = 0.5


@dataclass
class EmbeddingConfig:
    """
    Configuration for game content embeddings.

    Schema insight: 441 unique tags, ~20% empty descriptions.
    Strategy: tags are primary signal (repeat 3×), description is secondary.
    """
    model_name: str = "sentence-transformers/all-MiniLM-L6-v2"
    batch_size: int = 64
    use_gpu: bool = True               # Used when building; falls back to CPU without one
    faiss_index_type: str = "IVFFlat"
    faiss_nlist: int = 256
    faiss_nprobe: int = 32
    top_k: int = 50

    # Tag vocabulary discovered: 441 unique tags
    # Repeating tags gives them more semantic weight vs free-text description
    tag_repeat: int = 3


@dataclass
class CollaborativeConfig:
    """
    LightFM configuration.

    Schema insight: 84.6% positive recommendations creates class imbalance.
    WARP loss handles this naturally by focusing on top-K ranking.
    Use item features (tags) since we have 441 unique tag types.
    """
    num_components: int = 64
    loss: str = "warp"
    epochs: int = 30
    num_threads: int = -1              # -1 = use all available CPU cores
    learning_rate: float = 0.05
    item_alpha: float = 1e-6
    user_alpha: float = 1e-6
    max_sampled: int = 10
    random_seed: int = 42
    use_item_features: bool = True     # Use 441 tags as item features


@dataclass
class PopularityConfig:
    """
    Popularity score weights.

    Schema insight: positive_ratio is 0-100 (not 0-1), user_reviews range 10-239K.
    Both need normalization. We use log(user_reviews) to handle blockbuster skew.
    """
    positive_ratio_weight: float = 0.40
    review_count_weight: float = 0.30
    recency_weight: float = 0.20
    playtime_weight: float = 0.10
    max_age_years: int = 10


@dataclass
class HybridConfig:
    """
    Hybrid score weights — optimal ablation stage (Collaborative + Content).

    Final score = 0.65 * CF + 0.35 * CB + 0.00 * Popularity
    Achieves peak out-of-sample HitRate@20 = 17.8%, Recall@20 = 6.3%, NDCG@20 = 0.0404
    """
    cf_weight: float = 0.65
    cb_weight: float = 0.35
    pop_weight: float = 0.00
    top_n: int = 20
    diversity_factor: float = 0.15    # MMR lambda = 1 - diversity_factor

    def __post_init__(self):
        total = self.cf_weight + self.cb_weight + self.pop_weight
        assert abs(total - 1.0) < 1e-6, f"Weights must sum to 1.0, got {total}"


@dataclass
class EvaluationConfig:
    k_values: list = field(default_factory=lambda: [5, 10, 20])
    test_fraction: float = 0.10
    min_eval_interactions: int = 10
    random_seed: int = 42


# ─── Singleton Instances ───────────────────────────────────────────────────────

PREPROCESSING = PreprocessingConfig()
EMBEDDING     = EmbeddingConfig()
COLLAB        = CollaborativeConfig()
POPULARITY    = PopularityConfig()
HYBRID        = HybridConfig()
EVALUATION    = EvaluationConfig()


def ensure_dirs():
    """Create all required model output directories."""
    for d in [PREPROCESSED_DIR, CONTENT_DIR, COLLAB_DIR, HYBRID_DIR]:
        d.mkdir(parents=True, exist_ok=True)


if __name__ == "__main__":
    ensure_dirs()
    print("ML config loaded. Schema facts:")
    print(f"  Games:   {Schema.GAMES_PK} (PK)")
    print(f"  Users:   {Schema.USERS_PK} (PK, summary stats only)")
    print(f"  Recs:    {Schema.RECS_PK} (PK), unique (user,game) pairs={Schema.RECS_IS_UNIQUE_PAIR}")
    print(f"  Tags:    {Schema.UNIQUE_TAGS} unique tags")
    print(f"  Weights: CF={HYBRID.cf_weight} CB={HYBRID.cb_weight} Pop={HYBRID.pop_weight}")
