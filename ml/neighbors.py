"""
"People who liked this also liked": item-to-item similarity from Steam reviews.

The table holds, for each game, the games most often recommended by the same
people. It is built offline (scripts/build_neighbors.py) and needs no knowledge
of the person asking, so it works for anyone with a few games.
"""

from pathlib import Path
from typing import Dict, Iterable, Tuple

import numpy as np
from scipy import sparse

from ml.config import COLLAB_DIR

NEIGHBORS_PATH = Path(COLLAB_DIR) / "neighbors.npz"


def build_table(liked: sparse.csr_matrix, top_k: int = 50, min_shared: int = 3, shrink: float = 20.0):
    """
    Cosine similarity between games, from a users x games matrix of 1s.

    Pairs with few shared players are pulled towards zero (`shrink`), so two
    obscure games sharing three fans do not look like a perfect match.

    Returns (neighbors, scores), both games x top_k; unused slots are -1 and 0.
    """
    liked = liked.astype(np.float32).tocsc()
    n_items = liked.shape[1]
    fans = np.asarray(liked.sum(axis=0)).ravel()
    neighbors = np.full((n_items, top_k), -1, dtype=np.int32)
    scores = np.zeros((n_items, top_k), dtype=np.float32)

    step = 2000
    for start in range(0, n_items, step):
        shared = (liked[:, start:start + step].T @ liked).tocsr()
        for row in range(shared.shape[0]):
            game = start + row
            lo, hi = shared.indptr[row], shared.indptr[row + 1]
            others, count = shared.indices[lo:hi], shared.data[lo:hi]
            use = (others != game) & (count >= min_shared)
            others, count = others[use], count[use]
            if not len(others):
                continue
            sim = count / np.sqrt(fans[game] * fans[others]) * (count / (count + shrink))
            best = np.argsort(-sim)[:top_k]
            neighbors[game, :len(best)] = others[best]
            scores[game, :len(best)] = sim[best]
    return neighbors, scores


def save_table(app_ids: np.ndarray, neighbors: np.ndarray, scores: np.ndarray, path: Path = NEIGHBORS_PATH):
    np.savez_compressed(path, app_ids=app_ids.astype(np.int32), neighbors=neighbors, scores=scores.astype(np.float16))


class Neighbors:
    def __init__(self, path: Path = NEIGHBORS_PATH):
        with np.load(path) as data:
            self.app_ids = data["app_ids"]
            self._neighbors = data["neighbors"]
            self._scores = data["scores"].astype(np.float32)
        self._row: Dict[int, int] = {int(a): i for i, a in enumerate(self.app_ids)}

    def strongest_source(self, app_id: int, library: Iterable[Tuple[int, float]]):
        """The library game that contributed most to app_id's score, or None."""
        target = self._row.get(int(app_id))
        best, source = 0.0, None
        for owned, hours in library:
            row = self._row.get(int(owned))
            if row is None or target is None:
                continue
            vote = self._scores[row][self._neighbors[row] == target].sum() * (1.0 + np.log1p(max(hours, 0.0)))
            if vote > best:
                best, source = vote, int(owned)
        return source

    def scores_for(self, library: Iterable[Tuple[int, float]], top_k: int = 200) -> Dict[int, float]:
        """
        Score games against a library of (app_id, hours). Each owned game votes
        for its neighbours, with more say the longer it was played.
        """
        total = np.zeros(len(self.app_ids), dtype=np.float32)
        owned = []
        for app_id, hours in library:
            row = self._row.get(int(app_id))
            if row is None:
                continue
            owned.append(row)
            used = self._neighbors[row] >= 0
            np.add.at(total, self._neighbors[row][used], self._scores[row][used] * (1.0 + np.log1p(max(hours, 0.0))))
        total[owned] = 0
        best = np.argsort(-total)[:top_k]
        return {int(self.app_ids[i]): float(total[i]) for i in best if total[i] > 0}
