"""
How often do the top 20 recommendations contain a game the person went on to
like? Run scripts/build_neighbors.py first, then:

    python scripts/evaluate.py path/to/dataset-folder

Weights are chosen on one group of 2,000 people and reported on another.
"""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ml.content_based import build_cb_score_map, recommend_from_library
from ml.neighbors import Neighbors
from ml.predict import MIN_REC_REVIEWS, HybridRecommender, UserContext
from ml.ranking import HybridRanker, weighted_rating

K = 20


def hit_rates(tops, held):
    hits = [len(set(top) & held[u]) for u, top in tops.items()]
    return np.mean([h > 0 for h in hits]), np.mean([h / len(held[u]) for h, u in zip(hits, tops)])


def main(folder: str) -> None:
    folder = Path(folder)
    rec = HybridRecommender()
    rec.load()
    rec._neighbors = Neighbors(folder / "neighbors_eval.npz")  # built without the hidden likes
    history = pd.read_parquet(folder / "eval_history.parquet")
    held = {u: set(g) for u, g in pd.read_parquet(folder / "eval_held.parquet").groupby("user_id")["app_id"]}
    groups = json.loads((folder / "eval_users.json").read_text())
    libraries = {u: list(zip(g["app_id"].tolist(), g["hours"].tolist())) for u, g in history.groupby("user_id")}

    games = rec._games_df
    enough = set(games.loc[games["user_reviews"] >= MIN_REC_REVIEWS, "app_id"])
    popular = games[games["user_reviews"] >= 5000]
    popular = popular.loc[weighted_rating(popular).sort_values(ascending=False).index, "app_id"].tolist()

    def signals(user):
        library = libraries[user]
        owned = [a for a, _ in library]
        nb = rec._neighbors.scores_for(library)
        cb = build_cb_score_map(recommend_from_library(
            owned, [h for _, h in library], rec._game_id_to_embed_idx,
            rec._embed_idx_to_game_id, rec._embeddings, rec._faiss_index, top_k=200))
        ids = [a for a in set(nb) | set(cb) if a in enough and a not in owned]
        ranker = HybridRanker(rec._popularity_ranker, 0.0, 0.7, 0.3)
        parts = ranker.compute_hybrid_scores(ids, ranker._normalize_scores(nb), cb)
        return np.array(ids), np.array([[parts[a]["cf_score"], parts[a]["cb_score"], parts[a]["pop_score"]] for a in ids])

    def top(sig, weights):
        ids, parts = sig
        return ids[np.argsort(-(parts @ np.array(weights)))[:K]].tolist()

    tune = {u: signals(u) for u in groups["tune"] if u in held and u in libraries}
    grid = [(c / 20, b / 20, (20 - c - b) / 20) for c in range(21) for b in range(21 - c)]
    best = max(grid, key=lambda w: hit_rates({u: top(s, w) for u, s in tune.items()}, held)[0])
    print(f"best weights on tuning group (players, description, popularity): {best}")

    test = [u for u in groups["test"] if u in held and u in libraries]
    sigs = {u: signals(u) for u in test}
    methods = {
        "popular games only": {u: [a for a in popular if a not in {g for g, _ in libraries[u]}][:K] for u in test},
        "old method (description + popularity)": {u: top(sigs[u], (0.0, 0.7, 0.3)) for u in test},
        "players only": {u: top(sigs[u], (1.0, 0.0, 0.0)) for u in test},
        "new blend": {u: top(sigs[u], best) for u in test},
    }
    # The same two through the real code path, which also spreads out similar games
    for name, weights in (("old, as served", None), ("new, as served", best)):
        table = rec._neighbors
        if weights is None:
            rec._neighbors = None
        else:
            rec._hybrid_ranker = HybridRanker(rec._popularity_ranker, *weights, diversity_factor=rec.diversity_factor)
        methods[name] = {}
        for u in test:
            lib = libraries[u]
            context = UserContext(owned_games=lib, top_played_games=sorted(lib, key=lambda x: -x[1])[:10])
            methods[name][u] = [r.app_id for r in rec.recommend(context, n=K)]
        rec._neighbors = table

    print(f"{len(test)} test people, {K} recommendations each")
    for name, tops in methods.items():
        hit, recall = hit_rates(tops, held)
        print(f"  {name:40s} hit rate {hit:6.1%}   recall {recall:6.1%}")


if __name__ == "__main__":
    main(sys.argv[1])
