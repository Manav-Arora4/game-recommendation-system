"""
K-Fold Cross-Validation Module
================================
Performs K-Fold Cross-Validation for recommender system evaluation.

Why K-Fold CV for Recommender Systems?
  - Ensures metrics (Precision, Recall, NDCG, MAP, Hit Rate) are stable across different user subsets.
  - Computes Mean and Standard Deviation (confidence intervals) across folds.
  - Prevents data leakage: each user's interactions are split independently per fold.
"""

import argparse
import json
import logging
import sys
import time
from pathlib import Path
from typing import Dict, List, Set, Tuple

import numpy as np
from scipy import sparse

sys.path.insert(0, str(Path(__file__).parent.parent))

from ml.config import COLLAB, EVALUATION, ensure_dirs
from ml.preprocessing import load_artifacts
from ml.collaborative import MatrixFactorizationModel
from ml.evaluation import (
    precision_at_k,
    recall_at_k,
    ndcg_at_k,
    average_precision_at_k,
    hit_rate_at_k,
    catalog_coverage,
    intra_list_diversity,
)

log = logging.getLogger(__name__)


def run_kfold_cross_validation(
    interaction_matrix: sparse.csr_matrix,
    n_folds: int = 5,
    test_fraction: float = 0.20,
    k_values: List[int] = [5, 10, 20],
    n_users_per_fold: int = 500,
    random_seed: int = 42,
    games_df=None,
    game_id_map=None,
) -> Dict[str, Dict[str, float]]:
    """
    Perform N-Fold Cross-Validation.

    Returns:
        Dict mapping metric_name → {"mean": float, "std": float, "folds": List[float]}
    """
    import implicit

    rng = np.random.default_rng(random_seed)
    n_users, n_items = interaction_matrix.shape

    # Find users with enough interactions (≥ 6 interactions for valid split)
    row_counts = np.bincount(interaction_matrix.tocoo().row, minlength=n_users)
    valid_users = np.where(row_counts >= 6)[0]

    log.info(f"K-Fold CV: Found {len(valid_users):,} candidate users with ≥6 interactions.")

    # Shuffle users and partition into N folds
    shuffled_users = rng.permutation(valid_users)
    fold_size = len(shuffled_users) // n_folds

    # Build game tag sets for diversity
    game_tags = {}
    if games_df is not None and game_id_map is not None:
        for _, row in games_df.iterrows():
            idx = game_id_map.get(int(row["app_id"]))
            if idx is not None:
                tags = row.get("tags", [])
                game_tags[idx] = set(tags) if isinstance(tags, list) else set()

    fold_metrics: Dict[str, List[float]] = {}
    t_start_cv = time.time()

    for fold in range(n_folds):
        log.info(f"\n{'='*55}\n  STARTING FOLD {fold + 1}/{n_folds}\n{'='*55}")

        # Fold test users
        start_idx = fold * fold_size
        end_idx = start_idx + fold_size if fold < n_folds - 1 else len(shuffled_users)
        val_users = set(shuffled_users[start_idx:end_idx].tolist())

        # Sample val_users for fast evaluation if fold is large
        if n_users_per_fold < len(val_users):
            eval_val_users = set(rng.choice(list(val_users), size=n_users_per_fold, replace=False).tolist())
        else:
            eval_val_users = val_users

        # Build train matrix and val holdout sets
        matrix_coo = interaction_matrix.tocoo()
        train_rows, train_cols, train_data = [], [], []
        val_test_dict: Dict[int, Set[int]] = {}
        val_train_dict: Dict[int, Set[int]] = {}

        for user_row, item_col in zip(matrix_coo.row, matrix_coo.col):
            user_row = int(user_row)
            item_col = int(item_col)

            if user_row in val_users:
                # Store all interactions for this user to split
                val_test_dict.setdefault(user_row, set())
                val_train_dict.setdefault(user_row, set())
            else:
                train_rows.append(user_row)
                train_cols.append(item_col)
                train_data.append(1.0)

        # Split interactions for validation users into train and test
        for u in val_users:
            user_items = list(np.where(interaction_matrix[u].toarray()[0] > 0)[0])
            n_test = max(2, int(len(user_items) * test_fraction))
            shuffled = rng.permutation(user_items)
            test_set = set(shuffled[:n_test].tolist())
            train_set = set(shuffled[n_test:].tolist())

            val_test_dict[u] = test_set
            val_train_dict[u] = train_set

            # Add validation user's training items to training matrix
            for c in train_set:
                train_rows.append(u)
                train_cols.append(c)
                train_data.append(1.0)

        train_matrix = sparse.csr_matrix(
            (train_data, (train_rows, train_cols)),
            shape=interaction_matrix.shape,
            dtype=np.float32,
        )

        # Train BPR model on fold train_matrix
        log.info(f"  Training Implicit BPR on Fold {fold + 1} matrix: {train_matrix.shape}, nnz={train_matrix.nnz:,} ...")
        bpr = implicit.bpr.BayesianPersonalizedRanking(
            factors=64,
            iterations=20,
            learning_rate=0.05,
            regularization=1e-6,
            random_state=random_seed + fold,
        )
        bpr.fit(train_matrix.tocsr())

        user_factors = np.asarray(bpr.user_factors, dtype=np.float32)
        item_factors = np.asarray(bpr.item_factors, dtype=np.float32)
        model = MatrixFactorizationModel(bpr, user_factors, item_factors)

        # Evaluate on fold validation users
        fold_acc: Dict[str, List[float]] = {f"precision@{k}": [] for k in k_values}
        fold_acc.update({f"recall@{k}": [] for k in k_values})
        fold_acc.update({f"ndcg@{k}": [] for k in k_values})
        fold_acc.update({f"map@{k}": [] for k in k_values})
        fold_acc.update({f"hit_rate@{k}": [] for k in k_values})

        all_fold_recs = []
        max_k = max(k_values)

        for u in eval_val_users:
            relevant = val_test_dict.get(u, set())
            exclude = val_train_dict.get(u, set())

            if not relevant:
                continue

            scores = model.predict_user(u)
            if exclude:
                scores[list(exclude)] = -np.inf

            top_indices = np.argpartition(scores, -max_k)[-max_k:]
            top_indices = top_indices[np.argsort(scores[top_indices])[::-1]].tolist()
            all_fold_recs.append(top_indices)

            for k in k_values:
                fold_acc[f"precision@{k}"].append(precision_at_k(top_indices, relevant, k))
                fold_acc[f"recall@{k}"].append(recall_at_k(top_indices, relevant, k))
                fold_acc[f"ndcg@{k}"].append(ndcg_at_k(top_indices, relevant, k))
                fold_acc[f"map@{k}"].append(average_precision_at_k(top_indices, relevant, k))
                fold_acc[f"hit_rate@{k}"].append(hit_rate_at_k(top_indices, relevant, k))

        # Average metrics for this fold
        log.info(f"  Fold {fold + 1} Results:")
        for metric_name, vals in fold_acc.items():
            mean_val = float(np.mean(vals)) if vals else 0.0
            fold_metrics.setdefault(metric_name, []).append(mean_val)
            if "@20" in metric_name or "@10" in metric_name:
                log.info(f"    {metric_name}: {mean_val:.4f}")

    # Compute overall mean and std across all folds
    summary: Dict[str, Dict[str, float]] = {}
    for metric_name, fold_vals in fold_metrics.items():
        summary[metric_name] = {
            "mean": round(float(np.mean(fold_vals)), 4),
            "std": round(float(np.std(fold_vals)), 4),
            "folds": [round(v, 4) for v in fold_vals],
        }

    elapsed = time.time() - t_start_cv
    log.info(f"\n5-Fold Cross-Validation completed in {elapsed:.1f}s")
    return summary


def print_cv_report(cv_summary: Dict[str, Dict[str, float]]) -> None:
    """Pretty-print Cross-Validation Summary Report."""
    print("\n" + "=" * 65)
    print("  5-FOLD CROSS-VALIDATION SUMMARY REPORT (Mean +/- Std)")
    print("=" * 65)

    for prefix in ["precision", "recall", "ndcg", "map", "hit_rate"]:
        group = {k: v for k, v in cv_summary.items() if k.startswith(prefix + "@")}
        if group:
            print(f"\n  {prefix.upper()}:")
            for name in sorted(group.keys()):
                k = name.split("@")[1]
                m = group[name]["mean"]
                s = group[name]["std"]
                bar = "#" * int(m * 20)
                print(f"    @{k:>3}: {m:.4f} (+/- {s:.4f})  {bar}")

    print("=" * 65)


def main():
    parser = argparse.ArgumentParser(description="Run K-Fold Cross-Validation.")
    parser.add_argument("--folds", type=int, default=5, help="Number of folds (default 5).")
    parser.add_argument("--n-users", type=int, default=500, help="Users to sample per fold.")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    ensure_dirs()

    log.info("Loading preprocessed artifacts ...")
    matrix, user_id_map, game_id_map, games_df, _ = load_artifacts()

    cv_summary = run_kfold_cross_validation(
        interaction_matrix=matrix,
        n_folds=args.folds,
        n_users_per_fold=args.n_users,
        games_df=games_df,
        game_id_map=game_id_map,
    )

    print_cv_report(cv_summary)

    out_path = Path("models") / "cross_validation_results.json"
    with open(out_path, "w") as f:
        json.dump(cv_summary, f, indent=2)
    log.info(f"\nSaved cross-validation results → {out_path}")


if __name__ == "__main__":
    main()
