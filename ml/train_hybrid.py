#!/usr/bin/env python3
"""
Train Full Hybrid Pipeline
============================
Convenience script that runs all training steps in order:
  1. Preprocessing (skip if cached)
  2. Content embeddings + FAISS (skip if cached)
  3. Collaborative filtering (skip if cached)

Usage:
    python ml/train_hybrid.py               # Train all (skip cached)
    python ml/train_hybrid.py --force-all   # Force re-train everything
    python ml/train_hybrid.py --skip-cf     # Only re-train content
    python ml/train_hybrid.py --skip-cb     # Only re-train CF
"""

import argparse
import logging
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from ml.config import ensure_dirs
from ml.preprocessing import run_preprocessing, load_artifacts
from ml.embeddings import build_embeddings
from ml.collaborative import train_collaborative

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger(__name__)


def main():
    parser = argparse.ArgumentParser(description="Train the full hybrid recommendation pipeline.")
    parser.add_argument("--force-all", action="store_true", help="Force re-train all components.")
    parser.add_argument("--skip-cf", action="store_true", help="Skip collaborative filtering training.")
    parser.add_argument("--skip-cb", action="store_true", help="Skip content-based embedding training.")
    args = parser.parse_args()

    t_total = time.time()
    ensure_dirs()

    log.info("=" * 65)
    log.info("  STEAM RECOMMENDER — FULL HYBRID TRAINING PIPELINE")
    log.info("=" * 65)

    # Step 1: Preprocessing
    log.info("\n[1/3] Data Preprocessing ...")
    run_preprocessing(force=args.force_all)

    # Step 2: Content embeddings
    if not args.skip_cb:
        log.info("\n[2/3] Content Embeddings + FAISS Index ...")
        build_embeddings(force=args.force_all)
    else:
        log.info("\n[2/3] Content embeddings — SKIPPED")

    # Step 3: Collaborative filtering
    if not args.skip_cf:
        log.info("\n[3/3] Collaborative Filtering (LightFM) ...")
        matrix, user_id_map, game_id_map, _, _ = load_artifacts()
        train_collaborative(
            interaction_matrix=matrix,
            user_id_map=user_id_map,
            game_id_map=game_id_map,
            force=args.force_all,
        )
    else:
        log.info("\n[3/3] Collaborative filtering — SKIPPED")

    elapsed = time.time() - t_total
    log.info(f"\n{'='*65}")
    log.info(f"  Full training pipeline complete in {elapsed/60:.1f} minutes.")
    log.info(f"  Model artifacts saved in: models/")
    log.info(f"{'='*65}")


if __name__ == "__main__":
    main()
