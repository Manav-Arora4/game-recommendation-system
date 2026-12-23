"""
Game Embeddings Pipeline
=========================
Creates dense vector representations for every game using Sentence Transformers,
then builds a FAISS index for near-instant approximate nearest-neighbor search.

Why Sentence Transformers?
  - Pre-trained on massive text corpora, understands semantic meaning.
  - all-MiniLM-L6-v2 is 6× faster than large models with only ~5% accuracy drop.
  - 384-dimensional output is compact enough for FAISS to handle 50K vectors in RAM.

Why FAISS?
  - Facebook AI's vector similarity library.
  - IVFFlat with nprobe=32 gives <1ms query latency on 50K vectors.
  - GPU support available but not required.
"""

import logging
import pickle
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
import faiss

from ml.tags import with_list_tags
from ml.config import (
    CONTENT_DIR,
    EMBEDDING,
    FAISS_INDEX_PATH,
    GAME_EMBEDDINGS_PATH,
    GAME_ID_TO_IDX_PATH,
    GAMES_FEATURES_PATH,
    ensure_dirs,
)

log = logging.getLogger(__name__)


def _build_game_text(row: pd.Series) -> str:
    """
    Construct a single text document for each game combining all available signals.

    The tag list is repeated to upweight it relative to free-text description,
    since tags are curated and more reliable genre/mechanic indicators.
    """
    tags = row.get("tags", [])
    if not isinstance(tags, list):
        tags = []

    description = str(row.get("description", "")).strip()
    title = str(row.get("title", "")).strip()
    rating = str(row.get("rating", "")).strip()

    # Repeat tags 3× to give them more weight in the embedding
    tag_text = " ".join(tags * 3)

    parts = [title, rating, tag_text, description]
    return " | ".join(p for p in parts if p)


def build_embeddings(
    games_path: Path = GAMES_FEATURES_PATH,
    force: bool = False,
) -> Tuple[np.ndarray, Dict[int, int]]:
    """
    Load games, encode them with Sentence Transformers, save embeddings + FAISS index.

    Returns:
        embeddings    : np.ndarray [n_games × embedding_dim]
        game_id_to_idx: Dict[app_id → row_index_in_embeddings]
    """
    cfg = EMBEDDING
    ensure_dirs()

    # Check cache
    if not force and GAME_EMBEDDINGS_PATH.exists() and FAISS_INDEX_PATH.exists():
        log.info("✅ Embeddings already exist. Loading from cache ...")
        return load_embeddings()

    log.info("Loading games for embedding generation ...")
    games = with_list_tags(pd.read_parquet(str(games_path)))
    log.info(f"  {len(games):,} games loaded.")

    # Build text corpus
    log.info("Building text corpus ...")
    texts = games.apply(_build_game_text, axis=1).tolist()
    game_ids = games["app_id"].astype(int).tolist()
    game_id_to_idx = {gid: idx for idx, gid in enumerate(game_ids)}

    # Lazy import: sentence_transformers only needed here
    try:
        from sentence_transformers import SentenceTransformer
    except ImportError:
        raise ImportError(
            "sentence-transformers not installed. Run: pip install sentence-transformers"
        )

    log.info(f"Loading Sentence Transformer model: {cfg.model_name} ...")
    device = "cpu"
    if cfg.use_gpu:
        try:
            import torch
            if torch.cuda.is_available():
                device = "cuda"
                log.info("  GPU detected — using CUDA for encoding.")
            else:
                log.info("  No GPU detected — falling back to CPU.")
        except ImportError:
            log.info("  torch not available — using CPU.")

    model = SentenceTransformer(cfg.model_name, device=device)

    log.info(f"Encoding {len(texts):,} game descriptions (batch_size={cfg.batch_size}) ...")
    t0 = time.time()
    embeddings = model.encode(
        texts,
        batch_size=cfg.batch_size,
        show_progress_bar=True,
        convert_to_numpy=True,
        normalize_embeddings=True,  # L2-normalize for cosine similarity via dot product
    )
    log.info(f"  Encoding complete in {time.time()-t0:.1f}s. Shape: {embeddings.shape}")

    # Save raw embeddings
    np.save(str(GAME_EMBEDDINGS_PATH), embeddings.astype(np.float32))
    log.info(f"  ✅ Embeddings saved → {GAME_EMBEDDINGS_PATH}")

    # Save game_id → index mapping
    with open(GAME_ID_TO_IDX_PATH, "wb") as f:
        pickle.dump(game_id_to_idx, f, protocol=pickle.HIGHEST_PROTOCOL)
    log.info(f"  ✅ game_id_to_idx saved → {GAME_ID_TO_IDX_PATH}")

    # Build FAISS index
    _build_faiss_index(embeddings, cfg)

    return embeddings, game_id_to_idx


def _build_faiss_index(embeddings: np.ndarray, cfg) -> faiss.Index:
    """
    Build and save a FAISS index from the embedding matrix.

    Index type:
      - IVFFlat: Inverted File with flat (exact within cluster) search.
        Divides vectors into `nlist` Voronoi cells. At query time, searches
        `nprobe` cells. Excellent speed/accuracy tradeoff for 50K vectors.
      - Flat: Exact brute-force. Used as a fallback for small datasets.
    """
    n_vectors, dim = embeddings.shape
    log.info(f"Building FAISS index ({cfg.faiss_index_type}) for {n_vectors:,} vectors of dim {dim} ...")

    embeddings_f32 = embeddings.astype(np.float32)

    if cfg.faiss_index_type == "IVFFlat" and n_vectors > cfg.faiss_nlist * 10:
        # IVFFlat requires training
        quantizer = faiss.IndexFlatIP(dim)  # Inner product (cosine similarity since L2-normed)
        index = faiss.IndexIVFFlat(quantizer, dim, cfg.faiss_nlist, faiss.METRIC_INNER_PRODUCT)
        log.info(f"  Training IVFFlat index with nlist={cfg.faiss_nlist} ...")
        index.train(embeddings_f32)
        index.add(embeddings_f32)
        index.nprobe = cfg.faiss_nprobe
    else:
        # Fallback to exact Flat index
        log.info("  Using exact Flat index (dataset small enough or IVFFlat not viable).")
        index = faiss.IndexFlatIP(dim)
        index.add(embeddings_f32)

    faiss.write_index(index, str(FAISS_INDEX_PATH))
    log.info(f"  ✅ FAISS index saved → {FAISS_INDEX_PATH} ({index.ntotal:,} vectors)")
    return index


def load_embeddings() -> Tuple[np.ndarray, Dict[int, int]]:
    """Load embeddings and game_id_to_idx map from disk."""
    embeddings = np.load(str(GAME_EMBEDDINGS_PATH))
    with open(GAME_ID_TO_IDX_PATH, "rb") as f:
        game_id_to_idx = pickle.load(f)
    log.info(f"Loaded embeddings: {embeddings.shape}, {len(game_id_to_idx):,} game IDs.")
    return embeddings, game_id_to_idx


def load_faiss_index(nprobe: Optional[int] = None) -> faiss.Index:
    """Load the FAISS index from disk and set nprobe for query-time accuracy."""
    index = faiss.read_index(str(FAISS_INDEX_PATH))
    if nprobe is not None and hasattr(index, "nprobe"):
        index.nprobe = nprobe
    log.info(f"FAISS index loaded: {index.ntotal:,} vectors.")
    return index


def find_similar_games(
    query_game_ids: List[int],
    game_id_to_idx: Dict[int, int],
    embeddings: np.ndarray,
    index: faiss.Index,
    top_k: int = 20,
    exclude_ids: Optional[set] = None,
) -> List[Tuple[int, float]]:
    """
    Find the top-K games most similar to the given query game IDs.

    Uses the centroid of all query game embeddings as the search vector,
    which works well for "find games similar to my library".

    Args:
        query_game_ids : List of app_ids to use as query
        game_id_to_idx : Mapping from app_id to embedding row index
        embeddings     : Full embedding matrix
        index          : FAISS index
        top_k          : Number of results to return
        exclude_ids    : Set of app_ids to exclude (e.g., already owned games)

    Returns:
        List of (app_id, similarity_score) tuples, sorted by score descending.
    """
    if exclude_ids is None:
        exclude_ids = set()

    # Get embedding indices for valid query games
    valid_indices = [
        game_id_to_idx[gid]
        for gid in query_game_ids
        if gid in game_id_to_idx
    ]

    if not valid_indices:
        log.warning("No valid query games found in embedding index.")
        return []

    # Centroid query vector
    query_vec = embeddings[valid_indices].mean(axis=0, keepdims=True).astype(np.float32)

    # Retrieve more than top_k to account for exclusions
    k_search = min(top_k + len(exclude_ids) + 10, index.ntotal)
    distances, indices = index.search(query_vec, k_search)

    # Build inverse mapping: embedding_idx → app_id
    idx_to_game_id = {idx: gid for gid, idx in game_id_to_idx.items()}

    results = []
    for dist, idx in zip(distances[0], indices[0]):
        if idx < 0:
            continue
        game_id = idx_to_game_id.get(idx)
        if game_id is None or game_id in exclude_ids:
            continue
        results.append((game_id, float(dist)))
        if len(results) >= top_k:
            break

    return results


if __name__ == "__main__":
    import argparse
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

    parser = argparse.ArgumentParser(description="Build game embeddings and FAISS index.")
    parser.add_argument("--force", action="store_true", help="Force re-embedding even if cache exists.")
    args = parser.parse_args()

    embeddings, game_id_to_idx = build_embeddings(force=args.force)
    print(f"\n✅ Done. Embeddings shape: {embeddings.shape}")
    print(f"   FAISS index: {FAISS_INDEX_PATH}")
