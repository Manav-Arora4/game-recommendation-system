"""
Offline Evaluation Metrics
===========================
Evaluates recommendation quality using standard IR and RecSys metrics
on a held-out test set derived from the interactions data.

Metrics implemented:
  - Precision@K      : fraction of top-K recs that are relevant
  - Recall@K         : fraction of relevant items captured in top-K
  - NDCG@K           : Normalized Discounted Cumulative Gain (ranking quality)
  - MAP@K            : Mean Average Precision (ordering within top-K)
  - Hit Rate@K       : fraction of users with ≥1 relevant item in top-K
  - Coverage         : fraction of total games that appear in any recommendation
  - Novelty          : average popularity rank of recommended items (higher = more novel)
  - Diversity        : average pairwise tag-Jaccard dissimilarity within recommendation lists

Why these metrics?
  - Precision/Recall: standard IR metrics, easy to interpret
  - NDCG: accounts for ranking order (getting the best game first matters more)
  - MAP: global ordering quality across all K positions
  - Hit Rate: business metric — "did we at least help the user find something?"
  - Coverage/Novelty/Diversity: system-level health metrics to catch popularity bias
    and filter bubbles (a system that only recommends GTA V is not a good recommender)
"""

import logging
from typing import Dict, List, Optional, Set, Tuple

import numpy as np
import pandas as pd
from scipy import sparse

log = logging.getLogger(__name__)


# ─── Core metric functions ────────────────────────────────────────────────────

def precision_at_k(recommended: List[int], relevant: Set[int], k: int) -> float:
    """Fraction of top-K recommendations that are in the relevant set."""
    if k == 0:
        return 0.0
    top_k = recommended[:k]
    hits = sum(1 for item in top_k if item in relevant)
    return hits / k


def recall_at_k(recommended: List[int], relevant: Set[int], k: int) -> float:
    """Fraction of relevant items captured in the top-K recommendations."""
    if not relevant:
        return 0.0
    top_k = recommended[:k]
    hits = sum(1 for item in top_k if item in relevant)
    return hits / len(relevant)


def ndcg_at_k(recommended: List[int], relevant: Set[int], k: int) -> float:
    """
    Normalized Discounted Cumulative Gain at K.

    DCG weights relevant items by their log-discounted position.
    NDCG normalizes by the ideal DCG (all relevant items at the top).

    A score of 1.0 means perfect ranking — all relevant items before irrelevant ones.
    """
    top_k = recommended[:k]

    dcg = 0.0
    for i, item in enumerate(top_k):
        if item in relevant:
            # +2 because log2(1) = 0 and we want position 1 to be highest
            dcg += 1.0 / np.log2(i + 2)

    # Ideal DCG: best possible — all relevant items at the top
    n_relevant_in_k = min(len(relevant), k)
    idcg = sum(1.0 / np.log2(i + 2) for i in range(n_relevant_in_k))

    return dcg / idcg if idcg > 0 else 0.0


def average_precision_at_k(recommended: List[int], relevant: Set[int], k: int) -> float:
    """
    Average Precision at K.

    Mean of precision values at each position where a relevant item is found.
    Rewards recommenders that put relevant items earlier in the list.
    """
    if not relevant:
        return 0.0

    hits = 0
    cumulative_precision = 0.0

    for i, item in enumerate(recommended[:k]):
        if item in relevant:
            hits += 1
            cumulative_precision += hits / (i + 1)

    return cumulative_precision / min(len(relevant), k) if hits > 0 else 0.0


def hit_rate_at_k(recommended: List[int], relevant: Set[int], k: int) -> float:
    """1 if at least one recommended item is relevant, else 0."""
    return 1.0 if any(item in relevant for item in recommended[:k]) else 0.0


# ─── System-level metrics ─────────────────────────────────────────────────────

def catalog_coverage(
    all_recommendations: List[List[int]],
    total_items: int,
) -> float:
    """
    Fraction of the total item catalog that appears in any recommendation list.

    Low coverage (e.g., < 5%) indicates popularity bias — the system recommends
    the same small set of popular games to everyone.
    """
    recommended_items = set()
    for recs in all_recommendations:
        recommended_items.update(recs)
    return len(recommended_items) / total_items if total_items > 0 else 0.0


def novelty_score(
    all_recommendations: List[List[int]],
    popularity_scores: Dict[int, float],
) -> float:
    """
    Average self-information (novelty) of recommended items.

    Items with low popularity have high novelty. A recommender that only suggests
    blockbusters has low novelty; one that discovers hidden gems has high novelty.

    Novelty(i) = -log2(popularity(i) + ε)
    """
    eps = 1e-9
    total_novelty = 0.0
    total_count = 0

    for recs in all_recommendations:
        for item in recs:
            pop = popularity_scores.get(item, 0.0)
            total_novelty += -np.log2(pop + eps)
            total_count += 1

    return total_novelty / total_count if total_count > 0 else 0.0


def intra_list_diversity(
    recommendations: List[int],
    game_tags: Dict[int, Set[str]],
) -> float:
    """
    Average pairwise Jaccard dissimilarity between recommended games.

    A diverse list has games from very different genres/tags.
    Score of 1.0 = all games completely different, 0.0 = all identical.
    """
    if len(recommendations) < 2:
        return 0.0

    total_dissimilarity = 0.0
    count = 0

    for i in range(len(recommendations)):
        for j in range(i + 1, len(recommendations)):
            tags_i = game_tags.get(recommendations[i], set())
            tags_j = game_tags.get(recommendations[j], set())

            if not tags_i and not tags_j:
                sim = 0.0
            elif not tags_i or not tags_j:
                sim = 0.0
            else:
                sim = len(tags_i & tags_j) / len(tags_i | tags_j)

            total_dissimilarity += (1.0 - sim)
            count += 1

    return total_dissimilarity / count if count > 0 else 0.0


# ─── Evaluation Pipeline ─────────────────────────────────────────────────────

def create_train_test_split(
    interaction_matrix: sparse.csr_matrix,
    test_fraction: float = 0.10,
    min_test_interactions: int = 3,
    random_seed: int = 42,
) -> Tuple[sparse.csr_matrix, Dict[int, Set[int]]]:
    """
    Create a holdout test set by leaving out a fraction of interactions per user.

    Strategy: For each user with enough interactions, randomly withhold
    `test_fraction` of their interactions as ground truth.

    Returns:
        train_matrix : Interaction matrix with test interactions removed.
        test_dict    : {user_row_idx: set of withheld item_col_indices}
    """
    rng = np.random.default_rng(random_seed)
    matrix_coo = interaction_matrix.tocoo()

    # Group interactions by user
    user_interactions: Dict[int, List[int]] = {}
    for user_row, item_col in zip(matrix_coo.row, matrix_coo.col):
        user_interactions.setdefault(int(user_row), []).append(int(item_col))

    test_dict: Dict[int, Set[int]] = {}
    train_dict: Dict[int, Set[int]] = {}
    train_rows, train_cols, train_data = [], [], []

    for user_row, items in user_interactions.items():
        if len(items) < min_test_interactions * 2:
            # Not enough data to split — keep all in train
            train_dict[user_row] = set(items)
            for col in items:
                train_rows.append(user_row)
                train_cols.append(col)
                train_data.append(1.0)
            continue

        n_test = max(min_test_interactions, int(len(items) * test_fraction))
        n_test = min(n_test, len(items) // 2)  # Never withhold more than half

        shuffled = rng.permutation(items)
        test_items = set(shuffled[:n_test].tolist())
        train_items = set(shuffled[n_test:].tolist())

        test_dict[user_row] = test_items
        train_dict[user_row] = train_items
        for col in train_items:
            train_rows.append(user_row)
            train_cols.append(col)
            train_data.append(1.0)

    train_matrix = sparse.csr_matrix(
        (train_data, (train_rows, train_cols)),
        shape=interaction_matrix.shape,
        dtype=np.float32,
    )

    log.info(f"Train/test split: {len(test_dict):,} users in test set.")
    return train_matrix, test_dict, train_dict


def evaluate_model(
    recommender_fn,
    test_dict: Dict[int, Set[int]],
    train_dict: Optional[Dict[int, Set[int]]] = None,
    k_values: List[int] = [5, 10, 20],
    n_users_eval: int = 1000,
    total_items: int = 0,
    popularity_scores: Optional[Dict[int, float]] = None,
    game_tags: Optional[Dict[int, Set[str]]] = None,
    random_seed: int = 42,
) -> Dict[str, float]:
    """
    Evaluate a recommendation function against the holdout test set.

    Args:
        recommender_fn: Callable(user_row_idx, exclude_items) → List[item_col_idx]
                        Should return items sorted by predicted relevance descending.
        test_dict     : {user_row_idx: set of withheld item indices} (ground truth).
        train_dict    : {user_row_idx: set of train item indices} (already owned to exclude).
        k_values      : K values to evaluate at.
        n_users_eval  : Sample this many users for speed.
        total_items   : Total catalog size (for coverage metric).
        popularity_scores: {item_idx: score} for novelty metric.
        game_tags     : {item_idx: set of tags} for diversity metric.

    Returns:
        Dict of metric_name → value (averaged over all evaluated users).
    """
    rng = np.random.default_rng(random_seed)
    eval_users = list(test_dict.keys())

    if n_users_eval < len(eval_users):
        eval_users = rng.choice(eval_users, size=n_users_eval, replace=False).tolist()

    log.info(f"Evaluating on {len(eval_users):,} users at K={k_values} ...")

    # Accumulators
    metrics: Dict[str, List[float]] = {
        f"precision@{k}": [] for k in k_values
    }
    metrics.update({f"recall@{k}": [] for k in k_values})
    metrics.update({f"ndcg@{k}": [] for k in k_values})
    metrics.update({f"map@{k}": [] for k in k_values})
    metrics.update({f"hit_rate@{k}": [] for k in k_values})
    metrics["diversity"] = []

    all_recs: List[List[int]] = []
    max_k = max(k_values)

    for user_row in eval_users:
        relevant = test_dict[user_row]
        exclude = train_dict.get(user_row, set()) if train_dict else set()

        try:
            recommended = recommender_fn(user_row, exclude)[:max_k]
        except Exception as e:
            log.debug(f"Skipping user {user_row}: {e}")
            continue

        all_recs.append(recommended)

        for k in k_values:
            metrics[f"precision@{k}"].append(precision_at_k(recommended, relevant, k))
            metrics[f"recall@{k}"].append(recall_at_k(recommended, relevant, k))
            metrics[f"ndcg@{k}"].append(ndcg_at_k(recommended, relevant, k))
            metrics[f"map@{k}"].append(average_precision_at_k(recommended, relevant, k))
            metrics[f"hit_rate@{k}"].append(hit_rate_at_k(recommended, relevant, k))

        if game_tags:
            metrics["diversity"].append(intra_list_diversity(recommended, game_tags))

    # Compute means
    results = {name: float(np.mean(vals)) for name, vals in metrics.items() if vals}

    # System-level metrics
    if all_recs and total_items > 0:
        results["coverage"] = catalog_coverage(all_recs, total_items)

    if all_recs and popularity_scores:
        results["novelty"] = novelty_score(all_recs, popularity_scores)

    return results


def print_evaluation_report(metrics: Dict[str, float]) -> None:
    """Pretty-print the evaluation results."""
    print("\n" + "=" * 55)
    print("  RECOMMENDATION SYSTEM EVALUATION REPORT")
    print("=" * 55)

    # Group by metric type
    for prefix in ["precision", "recall", "ndcg", "map", "hit_rate"]:
        group = {k: v for k, v in metrics.items() if k.startswith(prefix + "@")}
        if group:
            print(f"\n  {prefix.upper()}:")
            for name, val in sorted(group.items()):
                k = name.split("@")[1]
                bar = "#" * int(val * 20)
                print(f"    @{k:>3}: {val:.4f}  {bar}")

    for name in ["coverage", "novelty", "diversity"]:
        if name in metrics:
            print(f"\n  {name.upper()}: {metrics[name]:.4f}")

    print("=" * 55)
