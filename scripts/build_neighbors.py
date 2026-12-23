"""
Build the player-based table from Kaggle's "Game Recommendations on Steam" (CC0)
and measure how well the recommender predicts what people went on to like.

    python scripts/build_neighbors.py path/to/recommendations.csv
"""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.csv as pacsv
from scipy import sparse

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ml.config import GAMES_FEATURES_PATH
from ml.neighbors import build_table, save_table

MIN_FANS = 20        # games with fewer recommendations have no reliable neighbours
TEST_USERS = 2000
HELD_OUT = 2         # each test user's latest likes, hidden from the table


def load_likes(csv_path: str, catalog: np.ndarray) -> pd.DataFrame:
    table = pacsv.read_csv(
        csv_path,
        convert_options=pacsv.ConvertOptions(
            include_columns=["app_id", "user_id", "is_recommended", "hours", "date"],
            column_types={"app_id": pa.int32(), "user_id": pa.int32(), "is_recommended": pa.bool_(),
                          "hours": pa.float32(), "date": pa.date32()},
        ),
    )
    table = table.filter(table["is_recommended"]).drop(["is_recommended"])
    likes = table.to_pandas(date_as_object=False)
    return likes[likes["app_id"].isin(catalog)]


def split(likes: pd.DataFrame):
    """Hide the latest likes of a sample of active users, for testing."""
    counts = likes["user_id"].value_counts()
    eligible = counts[(counts >= 5) & (counts <= 100)].index.to_numpy()
    rng = np.random.default_rng(42)
    users = rng.choice(eligible, size=2 * TEST_USERS, replace=False)
    theirs = likes[likes["user_id"].isin(users)].sort_values(["user_id", "date"], kind="stable")
    held = theirs.groupby("user_id").tail(HELD_OUT)
    history = theirs.drop(held.index)
    train = likes.drop(held.index)
    # First half chooses the blend weights, second half reports the result
    return train, history, held, users[:TEST_USERS], users[TEST_USERS:]


def make_table(likes: pd.DataFrame):
    fans = likes["app_id"].value_counts()
    app_ids = np.sort(fans[fans >= MIN_FANS].index.to_numpy())
    rows = likes[likes["app_id"].isin(app_ids)]
    users, _ = pd.factorize(rows["user_id"])
    games = np.searchsorted(app_ids, rows["app_id"].to_numpy())
    matrix = sparse.csr_matrix((np.ones(len(rows), np.float32), (users, games)), shape=(users.max() + 1, len(app_ids)))
    # One-review accounts say nothing about which games go together
    matrix = matrix[np.asarray(matrix.sum(axis=1)).ravel() >= 2]
    return app_ids, *build_table(matrix)


def main(csv_path: str) -> None:
    catalog = pd.read_parquet(GAMES_FEATURES_PATH, columns=["app_id"])["app_id"].to_numpy()
    likes = load_likes(csv_path, catalog)
    print(f"{len(likes):,} recommendations from {likes.user_id.nunique():,} people, up to {likes.date.max():%b %Y}")

    train, history, held, tune_users, test_users = split(likes)
    out = Path(csv_path).parent
    save_table(*make_table(train), path=out / "neighbors_eval.npz")
    history.to_parquet(out / "eval_history.parquet")
    held.to_parquet(out / "eval_held.parquet")
    (out / "eval_users.json").write_text(json.dumps({"tune": tune_users.tolist(), "test": test_users.tolist()}))
    print("evaluation table built")

    app_ids, neighbors, scores = make_table(likes)
    save_table(app_ids, neighbors, scores)
    print(f"table built for {len(app_ids):,} games")


if __name__ == "__main__":
    main(sys.argv[1])
