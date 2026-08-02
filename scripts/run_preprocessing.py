#!/usr/bin/env python3
"""
Master Preprocessing Runner
=============================
Single entry point to run the full data preprocessing pipeline.

Usage:
    python scripts/run_preprocessing.py              # Use cached if available
    python scripts/run_preprocessing.py --force      # Force full re-run
    python scripts/run_preprocessing.py --embeddings-only  # Only rebuild embeddings
    python scripts/run_preprocessing.py --matrix-only      # Only rebuild interaction matrix
"""

import argparse
import logging
import sys
import time
from pathlib import Path

# Add project root to Python path
sys.path.insert(0, str(Path(__file__).parent.parent))

from ml.config import ensure_dirs
from ml.preprocessing import run_preprocessing, artifacts_exist
from ml.embeddings import build_embeddings

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger(__name__)


def main():
    parser = argparse.ArgumentParser(
        description="Steam Recommender — Data Preprocessing Pipeline",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Full pipeline (first time)
  python scripts/run_preprocessing.py

  # Force re-run everything
  python scripts/run_preprocessing.py --force

  # Only rebuild FAISS embeddings
  python scripts/run_preprocessing.py --embeddings-only --force
        """,
    )
    parser.add_argument("--force", action="store_true",
                        help="Force re-run even if cached artifacts exist.")
    parser.add_argument("--embeddings-only", action="store_true",
                        help="Only rebuild game embeddings and FAISS index.")
    parser.add_argument("--matrix-only", action="store_true",
                        help="Only rebuild the user-item interaction matrix.")
    args = parser.parse_args()

    t_start = time.time()
    ensure_dirs()

    log.info("=" * 65)
    log.info("  STEAM GAME RECOMMENDER — PREPROCESSING PIPELINE")
    log.info("=" * 65)

    if args.embeddings_only:
        log.info("Running embeddings pipeline only ...")
        build_embeddings(force=args.force)
    elif args.matrix_only:
        log.info("Running interaction matrix pipeline only ...")
        run_preprocessing(force=args.force)
    else:
        # Full pipeline
        log.info("Step 1/2: Building interaction matrix ...")
        run_preprocessing(force=args.force)

        log.info("\nStep 2/2: Building game embeddings + FAISS index ...")
        build_embeddings(force=args.force)

    elapsed = time.time() - t_start
    log.info(f"\n{'=' * 65}")
    log.info(f"  ✅ All preprocessing complete in {elapsed/60:.1f} minutes.")
    log.info(f"{'=' * 65}")


if __name__ == "__main__":
    main()
