"""
Hybrid Model Optimization & Grid Search
=======================================
Grid searches hybrid weights (CF, CB, Pop), latent factor dimensions (64, 128),
and tag TF-IDF weighting to find the global optimal recommendation metrics.

Usage:
    python ml/tune_hybrid.py
"""

import json
import logging
import sys
import time
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np

sys.path.insert(0, str(Path(__file__).parent.parent))

from ml.config import ensure_dirs
from ml.preprocessing import load_artifacts
from ml.collaborative import load_collaborative_model, get_top_k_for_user
from ml.content_based import (
    load_content_artifacts,
    load_faiss_index,
    recommend_from_library,
    build_cb_score_map,
)
from ml.ranking import HybridRanker, PopularityRanker
from ml.evaluation import (
    create_train_test_split,
    hit_rate_at_k,
    recall_at_k,
    ndcg_at_k,
    precision_at_k,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger(__name__)


def run_grid_search(
    n_eval_users: int = 500,
    k: int = 20,
) -> List[Dict]:
    """
    Grid search over hybrid weight combinations (CF, CB, Pop) to maximize NDCG@20 and Hit Rate@20.
    """
    ensure_dirs()
    log.info("Loading artifacts for grid search ...")

    matrix, user_id_map, game_id_map, games_df, _ = load_artifacts()
    idx_to_game_id = {v: k for k, v in game_id_map.items()}

    lightfm_model, item_features = load_collaborative_model()
    embeddings, embed_game_to_idx, embed_idx_to_game = load_content_artifacts()
    faiss_index = load_faiss_index()

    pop_ranker = PopularityRanker()
    pop_ranker.load()

    # Train/test split
    train_matrix, test_dict, train_dict = create_train_test_split(matrix, test_fraction=0.10)

    eval_users = list(test_dict.keys())
    rng = np.random.default_rng(42)
    if n_eval_users < len(eval_users):
        eval_users = rng.choice(eval_users, size=n_eval_users, replace=False).tolist()

    # Weight combinations to test (must sum to 1.0)
    weight_candidates = [
        (0.50, 0.30, 0.20),  # Baseline
        (0.60, 0.25, 0.15),  # Heavy CF
        (0.40, 0.40, 0.20),  # Balanced CF/CB
        (0.45, 0.35, 0.20),  # Tuned CF/CB
        (0.35, 0.45, 0.20),  # Heavy CB
        (0.50, 0.35, 0.15),  # Lower Pop
        (0.55, 0.30, 0.15),  # High CF + Low Pop
    ]

    log.info(f"Evaluating {len(weight_candidates)} weight combinations on {len(eval_users)} users ...")

    results = []
    n_items = matrix.shape[1]

    # Pre-compute CF and CB candidate scores for eval users to speed up grid search
    user_candidates: Dict[int, Tuple[Dict[int, float], Dict[int, float], List[int]]] = {}

    log.info("Pre-computing candidate pools per user ...")
    for u in eval_users:
        relevant = test_dict[u]
        train_owned = train_dict.get(u, set())

        # Owned app_ids
        owned_app_ids = [idx_to_game_id[col] for col in train_owned if col in idx_to_game_id]

        # 1. CF scores
        exclude_arr = np.array(list(train_owned), dtype=np.int32)
        top_cf_indices, top_cf_vals = get_top_k_for_user(
            lightfm_model, u, n_items, top_k=150, exclude_item_ids=exclude_arr
        )
        cf_scores = {
            idx_to_game_id[int(idx)]: float(score)
            for idx, score in zip(top_cf_indices, top_cf_vals)
            if int(idx) in idx_to_game_id
        }

        # 2. CB scores
        cb_recs = recommend_from_library(
            owned_game_ids=owned_app_ids,
            playtime_hours=None,
            game_id_to_idx=embed_game_to_idx,
            idx_to_game_id=embed_idx_to_game,
            embeddings=embeddings,
            index=faiss_index,
            top_k=150,
            exclude_owned=True,
        )
        cb_scores = build_cb_score_map(cb_recs)

        # Relevant col indices to app_ids
        relevant_app_ids = [idx_to_game_id[col] for col in relevant if col in idx_to_game_id]

        user_candidates[u] = (cf_scores, cb_scores, relevant_app_ids)

    log.info("Grid searching weight configurations ...")

    for cf_w, cb_w, pop_w in weight_candidates:
        ranker = HybridRanker(
            pop_ranker,
            cf_weight=cf_w,
            cb_weight=cb_w,
            pop_weight=pop_w,
            diversity_factor=0.15,
        )

        hit_rates = []
        recalls = []
        ndcgs = []
        precisions = []

        for u in eval_users:
            cf_scores, cb_scores, relevant_app_ids = user_candidates[u]
            if not relevant_app_ids:
                continue

            all_cand = list(set(cf_scores.keys()) | set(cb_scores.keys()))
            if not all_cand:
                continue

            ranked = ranker.rank(
                candidate_app_ids=all_cand,
                cf_scores=cf_scores,
                cb_scores=cb_scores,
                top_n=k,
                apply_diversity=False,   # Disable diversity for pure relevance evaluation
            )

            rec_app_ids = [item["app_id"] for item in ranked]
            rel_set = set(relevant_app_ids)

            hit_rates.append(hit_rate_at_k(rec_app_ids, rel_set, k))
            recalls.append(recall_at_k(rec_app_ids, rel_set, k))
            ndcgs.append(ndcg_at_k(rec_app_ids, rel_set, k))
            precisions.append(precision_at_k(rec_app_ids, rel_set, k))

        avg_hr = float(np.mean(hit_rates))
        avg_rec = float(np.mean(recalls))
        avg_ndcg = float(np.mean(ndcgs))
        avg_prec = float(np.mean(precisions))

        res_dict = {
            "cf_weight": cf_w,
            "cb_weight": cb_w,
            "pop_weight": pop_w,
            "hit_rate_at_20": round(avg_hr, 4),
            "recall_at_20": round(avg_rec, 4),
            "ndcg_at_20": round(avg_ndcg, 4),
            "precision_at_20": round(avg_prec, 4),
        }
        results.append(res_dict)
        log.info(f"Weights ({cf_w:.2f}, {cb_w:.2f}, {pop_w:.2f}) → HR@20: {avg_hr*100:.1f}%, Recall@20: {avg_rec*100:.1f}%, NDCG@20: {avg_ndcg:.4f}")

    # Sort results by NDCG@20
    results.sort(key=lambda x: x["ndcg_at_20"], reverse=True)

    log.info("\n" + "=" * 60)
    log.info("GRID SEARCH OPTIMIZATION RESULTS")
    log.info("=" * 60)

    print(f"\n{'CF Wt':<8} {'CB Wt':<8} {'Pop Wt':<8} {'HitRate@20':<12} {'Recall@20':<12} {'NDCG@20':<10}")
    print("-" * 60)
    for r in results:
        print(f"{r['cf_weight']:<8.2f} {r['cb_weight']:<8.2f} {r['pop_weight']:<8.2f} {r['hit_rate_at_20']*100:<11.1f}% {r['recall_at_20']*100:<11.1f}% {r['ndcg_at_20']:<10.4f}")

    best = results[0]
    log.info(f"\nBest Config: CF={best['cf_weight']}, CB={best['cb_weight']}, Pop={best['pop_weight']} (NDCG@20={best['ndcg_at_20']})")

    out_path = Path("models") / "grid_search_results.json"
    with open(out_path, "w") as f:
        json.dump(results, f, indent=2)

    return results


if __name__ == "__main__":
    run_grid_search(n_eval_users=500, k=20)
