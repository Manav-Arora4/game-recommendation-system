#!/usr/bin/env python3
"""
Train Content-Based Embedding Model
======================================
Builds Sentence Transformer embeddings for all games and creates FAISS index.

Usage:
    python ml/train_content.py
    python ml/train_content.py --force   # Force re-encode even if cached
"""

import argparse
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from ml.config import ensure_dirs
from ml.preprocessing import run_preprocessing
from ml.embeddings import build_embeddings

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)


def main():
    parser = argparse.ArgumentParser(description="Train game content embeddings + FAISS index.")
    parser.add_argument("--force", action="store_true", help="Force re-encoding even if cache exists.")
    args = parser.parse_args()

    ensure_dirs()

    # Ensure games_features.parquet exists
    run_preprocessing(force=False)

    # Build embeddings
    embeddings, game_id_to_idx = build_embeddings(force=args.force)
    print(f"\nDone. Embeddings: {embeddings.shape}")
    print(f"  FAISS index built for {len(game_id_to_idx):,} games")


if __name__ == "__main__":
    main()
