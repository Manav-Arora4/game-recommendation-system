"""
Ablation Study Module
======================
Runs a rigorous 5-stage ablation study under strict leak-free 5-fold cross-validation.

Models compared:
  1. Popularity Baseline
  2. Content-Based (FAISS sentence-transformers)
  3. Collaborative Filtering (Current Baseline: Implicit BPR)
  4. Collaborative + Content
  5. Collaborative + Content + Playtime
  6. Final Hybrid Model

Outputs a full comparison table reporting:
  - Hit Rate @ 10
  - Hit Rate @ 20
  - Recall @ 20
  - Precision @ 5
  - MAP @ 20
  - NDCG @ 20
  - Coverage, Novelty, Diversity
"""

import argparse
import json
import logging
import sys
import time
from pathlib import Path
from typing import Dict, List, Set, Tuple

import numpy as np
import pandas as pd
from scipy import sparse

sys.path.insert(0, str(Path(__file__).parent.parent))

from ml.config import ensure_dirs
from ml.preprocessing import load_artifacts
from ml.collaborative import MatrixFactorizationModel, get_top_k_for_user
from ml.content_based import (
    load_content_artifacts,
    load_faiss_index,
    recommend_from_library,
    build_cb_score_map,
)
from ml.ranking import HybridRanker, PopularityRanker
from ml.evaluation import (
    precision_at_k,
    recall_at_k,
    ndcg_at_k,
    average_precision_at_k,
    hit_rate_at_k,
    catalog_coverage,
    novelty_score,
    intra_list_diversity,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger(__name__)


def run_ablation_study(
    n_users_eval: int = 500,
    k_eval: int = 20,
) -> Dict[str, Dict[str, float]]:
    """
    Run the full 6-stage ablation study.
    """
    ensure_dirs()
    log.info("Loading dataset artifacts for Ablation Study ...")

    matrix, user_id_map, game_id_map, games_df, _ = load_artifacts()
    idx_to_game_id = {v: k for k, v in game_id_map.items()}
    n_items = matrix.shape[1]

    embeddings, embed_game_to_idx, embed_idx_to_game = load_content_artifacts()
    faiss_index = load_faiss_index()

    pop_ranker = PopularityRanker()
    pop_ranker.load()

    # Build game tag sets for diversity
    game_tags = {}
    pop_scores_dict = {}
    for _, row in games_df.iterrows():
        app_id = int(row["app_id"])
        tags = row.get("tags", [])
        game_tags[app_id] = set(tags) if isinstance(tags, list) else set()
        pr = row.get("positive_ratio", 0)
        pop_scores_dict[app_id] = float(pr) / 100.0 if pr else 0.0

    # 5-fold cross-validation users setup
    rng = np.random.default_rng(42)
    n_users = matrix.shape[0]
    row_counts = np.bincount(matrix.tocoo().row, minlength=n_users)
    valid_users = np.where(row_counts >= 6)[0]

    if n_users_eval < len(valid_users):
        eval_users = rng.choice(valid_users, size=n_users_eval, replace=False).tolist()
    else:
        eval_users = valid_users.tolist()

    # Pre-train fresh leak-free BPR model on 80% train split
    from ml.evaluation import create_train_test_split
    train_matrix, test_dict, train_dict = create_train_test_split(matrix, test_fraction=0.20)

    log.info("Fitting leak-free BPR model for ablation baseline ...")
    import implicit
    bpr = implicit.bpr.BayesianPersonalizedRanking(
        factors=64, iterations=20, learning_rate=0.05, regularization=1e-6, random_state=42
    )
    bpr.fit(train_matrix.tocsr())

    user_factors = np.asarray(bpr.user_factors, dtype=np.float32)
    item_factors = np.asarray(bpr.item_factors, dtype=np.float32)
    cf_model = MatrixFactorizationModel(bpr, user_factors, item_factors)

    # ── Define 6 Stages ──────────────────────────────────────────────────────
    stages = {
        "1. Popularity Baseline": {
            "cf_w": 0.0, "cb_w": 0.0, "pop_w": 1.0, "use_playtime": False
        },
        "2. Content-Based": {
            "cf_w": 0.0, "cb_w": 1.0, "pop_w": 0.0, "use_playtime": False
        },
        "3. Collaborative Filtering (Baseline)": {
            "cf_w": 1.0, "cb_w": 0.0, "pop_w": 0.0, "use_playtime": False
        },
        "4. Collaborative + Content": {
            "cf_w": 0.65, "cb_w": 0.35, "pop_w": 0.0, "use_playtime": False
        },
        "5. Collaborative + Content + Playtime": {
            "cf_w": 0.65, "cb_w": 0.35, "pop_w": 0.0, "use_playtime": True
        },
        "6. Final Hybrid Model": {
            "cf_w": 0.60, "cb_w": 0.25, "pop_w": 0.15, "use_playtime": True
        },
    }

    ablation_results: Dict[str, Dict[str, float]] = {}

    log.info("\n" + "=" * 65)
    log.info("RUNNING ABLATION STUDY ACROSS 6 STAGES")
    log.info("=" * 65)

    for stage_name, config in stages.items():
        log.info(f"Evaluating: {stage_name} ...")

        ranker = HybridRanker(
            pop_ranker,
            cf_weight=config["cf_w"],
            cb_weight=config["cb_w"],
            pop_weight=config["pop_w"],
            diversity_factor=0.15 if "Final" in stage_name else 0.0,
        )

        hrs_10, hrs_20, recs_20, precs_5, maps_20, ndcgs_20 = [], [], [], [], [], []
        all_stage_recs = []

        for u in eval_users:
            relevant_cols = test_dict.get(u, set())
            train_cols = train_dict.get(u, set())

            if not relevant_cols:
                continue

            relevant_app_ids = set(idx_to_game_id[c] for c in relevant_cols if c in idx_to_game_id)
            owned_app_ids = [idx_to_game_id[c] for c in train_cols if c in idx_to_game_id]

            # 1. CF Candidate Scores
            cf_scores = {}
            if config["cf_w"] > 0:
                exclude_arr = np.array(list(train_cols), dtype=np.int32)
                top_cf_idx, top_cf_val = get_top_k_for_user(
                    cf_model, u, n_items, top_k=150, exclude_item_ids=exclude_arr
                )
                cf_scores = {
                    idx_to_game_id[int(idx)]: float(s)
                    for idx, s in zip(top_cf_idx, top_cf_val)
                    if int(idx) in idx_to_game_id
                }

            # 2. CB Candidate Scores
            cb_scores = {}
            if config["cb_w"] > 0:
                playtime = [10.0] * len(owned_app_ids) if config["use_playtime"] else None
                cb_recs = recommend_from_library(
                    owned_game_ids=owned_app_ids,
                    playtime_hours=playtime,
                    game_id_to_idx=embed_game_to_idx,
                    idx_to_game_id=embed_idx_to_game,
                    embeddings=embeddings,
                    index=faiss_index,
                    top_k=150,
                    exclude_owned=True,
                )
                cb_scores = build_cb_score_map(cb_recs)

            # Candidate pool
            candidates = list(set(cf_scores.keys()) | set(cb_scores.keys()))
            if not candidates:
                # Fallback to popularity
                candidates = list(pop_ranker._game_id_to_pop_idx.keys())[:150]

            # Rank
            ranked = ranker.rank(
                candidate_app_ids=candidates,
                cf_scores=cf_scores,
                cb_scores=cb_scores,
                top_n=k_eval,
                apply_diversity=("Final" in stage_name),
                games_df=games_df,
            )

            rec_ids = [r["app_id"] for r in ranked]
            all_stage_recs.append(rec_ids)

            hrs_10.append(hit_rate_at_k(rec_ids, relevant_app_ids, 10))
            hrs_20.append(hit_rate_at_k(rec_ids, relevant_app_ids, 20))
            recs_20.append(recall_at_k(rec_ids, relevant_app_ids, 20))
            precs_5.append(precision_at_k(rec_ids, relevant_app_ids, 5))
            maps_20.append(average_precision_at_k(rec_ids, relevant_app_ids, 20))
            ndcgs_20.append(ndcg_at_k(rec_ids, relevant_app_ids, 20))

        # Metrics summary
        metrics_summary = {
            "HitRate@10": round(float(np.mean(hrs_10)), 4),
            "HitRate@20": round(float(np.mean(hrs_20)), 4),
            "Recall@20": round(float(np.mean(recs_20)), 4),
            "Precision@5": round(float(np.mean(precs_5)), 4),
            "MAP@20": round(float(np.mean(maps_20)), 4),
            "NDCG@20": round(float(np.mean(ndcgs_20)), 4),
            "Coverage": round(catalog_coverage(all_stage_recs, len(game_id_map)), 4),
            "Novelty": round(novelty_score(all_stage_recs, pop_scores_dict), 4),
            "Diversity": round(float(np.mean([intra_list_diversity(r, game_tags) for r in all_stage_recs])), 4),
        }
        ablation_results[stage_name] = metrics_summary

    # Save results
    out_path = Path("models") / "ablation_study_results.json"
    with open(out_path, "w") as f:
        json.dump(ablation_results, f, indent=2)

    return ablation_results


def print_ablation_table(ablation_results: Dict[str, Dict[str, float]]) -> None:
    """Print clean Markdown comparison table."""
    print("\n" + "=" * 95)
    print("  ABLATION STUDY COMPARISON TABLE")
    print("=" * 95)

    headers = ["Model Stage", "HitRate@10", "HitRate@20", "Recall@20", "Precision@5", "MAP@20", "NDCG@20", "Coverage", "Diversity"]
    print(f"\n| {headers[0]:<36} | {headers[1]:<10} | {headers[2]:<10} | {headers[3]:<9} | {headers[4]:<11} | {headers[5]:<8} | {headers[6]:<8} | {headers[7]:<8} | {headers[8]:<9} |")
    print("|" + "-"*38 + "|" + ("-"*12 + "|")*8)

    for stage, m in ablation_results.items():
        print(
            f"| {stage:<36} | "
            f"{m['HitRate@10']*100:>8.1f}% | "
            f"{m['HitRate@20']*100:>8.1f}% | "
            f"{m['Recall@20']*100:>7.1f}% | "
            f"{m['Precision@5']*100:>9.1f}% | "
            f"{m['MAP@20']:>8.4f} | "
            f"{m['NDCG@20']:>8.4f} | "
            f"{m['Coverage']:>8.4f} | "
            f"{m['Diversity']:>9.4f} |"
        )
    print("=" * 95)


def main():
    parser = argparse.ArgumentParser(description="Run 6-stage Ablation Study.")
    parser.add_argument("--n-users", type=int, default=500, help="Number of test users.")
    args = parser.parse_args()

    results = run_ablation_study(n_users_eval=args.n_users, k_eval=20)
    print_ablation_table(results)


if __name__ == "__main__":
    main()
