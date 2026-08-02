#!/usr/bin/env python3
"""
Train Collaborative Filtering Model
=====================================
Runs preprocessing (if needed) then trains the LightFM model.

Usage:
    python ml/train_collaborative.py
    python ml/train_collaborative.py --force        # Force re-train
    python ml/train_collaborative.py --epochs 50    # Override epochs
    python ml/train_collaborative.py --sample 0.1  # Use 10% of data (dev mode)
"""

import argparse
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from ml.config import COLLAB, ensure_dirs
from ml.preprocessing import run_preprocessing, load_artifacts
from ml.collaborative import train_collaborative

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)


def main():
    parser = argparse.ArgumentParser(description="Train LightFM collaborative filtering model.")
    parser.add_argument("--force", action="store_true", help="Force re-train even if saved model exists.")
    parser.add_argument("--epochs", type=int, default=None, help="Override number of training epochs.")
    parser.add_argument("--components", type=int, default=None, help="Override number of latent components.")
    parser.add_argument("--sample", type=float, default=None, help="User sample fraction (0.0-1.0) for dev mode.")
    args = parser.parse_args()

    ensure_dirs()

    # Override config if CLI args provided
    if args.epochs:
        COLLAB.epochs = args.epochs
    if args.components:
        COLLAB.num_components = args.components

    # Step 1: Ensure preprocessed data exists
    if args.sample:
        from ml.config import PREPROCESSING
        PREPROCESSING.user_sample_fraction = args.sample
        logging.info(f"Dev mode: using {args.sample*100:.0f}% of users")
        run_preprocessing(force=True)
    else:
        run_preprocessing(force=False)

    # Step 2: Load preprocessed data
    matrix, user_id_map, game_id_map, games, popularity_scores = load_artifacts()

    # Step 3: Train
    model = train_collaborative(
        interaction_matrix=matrix,
        user_id_map=user_id_map,
        game_id_map=game_id_map,
        force=args.force,
    )

    print(f"\nDone. Model saved to models/collaborative/")
    print(f"  Components: {model.no_components}, Loss: {model.loss}")


if __name__ == "__main__":
    main()
