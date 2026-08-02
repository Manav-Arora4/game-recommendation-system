#!/usr/bin/env python3
"""
Offline Evaluation Runner
===========================
Evaluates the trained hybrid model against a held-out test set
and prints a comprehensive metrics report.

Usage:
    python ml/evaluate.py
    python ml/evaluate.py --k 5 10 20    # Evaluate at K=5,10,20
    python ml/evaluate.py --n-users 500  # Sample 500 users
"""

import argparse
import logging
import sys
from pathlib import Path
from typing import List, Set

import numpy as np

sys.path.insert(0, str(Path(__file__).parent.parent))

from ml.config import EVALUATION, ensure_dirs
from ml.preprocessing import load_artifacts
from ml.collaborative import load_collaborative_model, get_top_k_for_user
from ml.evaluation import (
    create_train_test_split,
    evaluate_model,
    print_evaluation_report,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger(__name__)


def main():
    parser = argparse.ArgumentParser(description="Evaluate the hybrid recommendation model.")
    parser.add_argument("--k", nargs="+", type=int, default=[5, 10, 20], help="K values for evaluation.")
    parser.add_argument("--n-users", type=int, default=1000, help="Number of users to evaluate on.")
    parser.add_argument("--test-frac", type=float, default=0.1, help="Test holdout fraction.")
    args = parser.parse_args()

    ensure_dirs()

    log.info("Loading artifacts ...")
    matrix, user_id_map, game_id_map, games_df, popularity_scores = load_artifacts()
    idx_to_game_id = {v: k for k, v in game_id_map.items()}

    log.info("Creating leak-free train/test split ...")
    train_matrix, test_dict, train_dict = create_train_test_split(
        matrix,
        test_fraction=args.test_frac,
        random_seed=EVALUATION.random_seed,
    )

    log.info("Training fresh collaborative filtering model on train split ONLY (preventing data leakage) ...")
    import implicit
    bpr = implicit.bpr.BayesianPersonalizedRanking(
        factors=64,
        iterations=20,
        learning_rate=0.05,
        regularization=1e-6,
        random_state=EVALUATION.random_seed,
    )
    bpr.fit(train_matrix.tocsr())

    user_factors = np.asarray(bpr.user_factors, dtype=np.float32)
    item_factors = np.asarray(bpr.item_factors, dtype=np.float32)
    from ml.collaborative import MatrixFactorizationModel
    lightfm_model = MatrixFactorizationModel(bpr, user_factors, item_factors)
    item_features = None

    # Build game tag sets for diversity metric
    log.info("Building game tag sets for diversity metric ...")
    game_tags = {}
    for _, row in games_df.iterrows():
        idx = game_id_map.get(int(row["app_id"]))
        if idx is not None:
            tags = row.get("tags", [])
            game_tags[idx] = set(tags) if isinstance(tags, list) else set()

    # Build popularity score dict indexed by item col index
    pop_scores_by_idx = {}
    for app_id, idx in game_id_map.items():
        game_row = games_df[games_df["app_id"] == app_id]
        if not game_row.empty:
            pr = game_row.iloc[0].get("positive_ratio", 0)
            pop_scores_by_idx[idx] = float(pr) / 100.0 if pr else 0.0

    # Define the recommender function for the evaluator
    n_items = matrix.shape[1]

    def cf_recommender_fn(user_row: int, exclude_items: Set[int]) -> List[int]:
        exclude_arr = np.array(list(exclude_items), dtype=np.int32)
        top_indices, _ = get_top_k_for_user(
            lightfm_model,
            user_row,
            n_items,
            top_k=max(args.k),
            exclude_item_ids=exclude_arr,
            item_features=item_features,
        )
        return top_indices.tolist()

    log.info(f"Evaluating on {args.n_users} users at K={args.k} ...")
    metrics = evaluate_model(
        recommender_fn=cf_recommender_fn,
        test_dict=test_dict,
        train_dict=train_dict,
        k_values=args.k,
        n_users_eval=args.n_users,
        total_items=n_items,
        popularity_scores=pop_scores_by_idx,
        game_tags=game_tags,
    )

    print_evaluation_report(metrics)

    # Save metrics to file
    import json
    out_path = Path("models") / "evaluation_metrics.json"
    with open(out_path, "w") as f:
        json.dump(metrics, f, indent=2)
    log.info(f"\nMetrics saved to {out_path}")


if __name__ == "__main__":
    main()
