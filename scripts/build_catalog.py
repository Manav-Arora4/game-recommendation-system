"""
Rebuild the game catalog and similarity model from the FronkonGames Steam dataset
(MIT, https://huggingface.co/datasets/FronkonGames/steam-games-dataset).

    python scripts/build_catalog.py path/to/games.csv
"""

import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ml.config import GAME_ID_MAP_PATH, GAMES_FEATURES_PATH, POPULARITY_SCORES_PATH
from ml.embeddings import build_embeddings
from ml.preprocessing import compute_popularity_scores

MIN_REVIEWS = 10
# Adult-only titles and non-games
SKIP_TAGS = {"Hentai", "NSFW", "Software", "Utilities"}


def rating_label(ratio: float, reviews: int) -> str:
    """Steam's review wording."""
    if ratio >= 95 and reviews >= 500:
        return "Overwhelmingly Positive"
    if ratio >= 80:
        return "Very Positive" if reviews >= 50 else "Positive"
    if ratio >= 70:
        return "Mostly Positive"
    if ratio >= 40:
        return "Mixed"
    return "Mostly Negative" if ratio >= 20 else "Negative"


def build_catalog(csv_path: str) -> pd.DataFrame:
    columns = ["AppID", "Name", "Release date", "Price", "Discount", "About the game", "Header image",
               "Windows", "Mac", "Linux", "Positive", "Negative", "Tags"]
    raw = pd.read_csv(csv_path, usecols=columns).dropna(subset=["Name", "Tags"])

    reviews = raw["Positive"] + raw["Negative"]
    tags = raw["Tags"].str.split(",")
    keep = (reviews >= MIN_REVIEWS) & ~tags.map(lambda t: bool(SKIP_TAGS & set(t)))
    raw, reviews, tags = raw[keep], reviews[keep], tags[keep]

    ratio = (100 * raw["Positive"] / reviews).round()
    released = pd.to_datetime(raw["Release date"], errors="coerce", format="mixed")
    discount = raw["Discount"].fillna(0).astype(float)
    price = raw["Price"].fillna(0).astype(float)

    games = pd.DataFrame({
        "app_id": raw["AppID"].astype(int),
        "title": raw["Name"].astype(str),
        "date_release": released,
        "win": raw["Windows"].astype(bool),
        "mac": raw["Mac"].astype(bool),
        "linux": raw["Linux"].astype(bool),
        "rating": [rating_label(r, n) for r, n in zip(ratio, reviews)],
        "positive_ratio": ratio.astype(float),
        "user_reviews": reviews.astype(int),
        "price_final": price,
        "price_original": (price / (1 - discount.clip(upper=99) / 100)).round(2),
        "discount": discount,
        "steam_deck": False,
        # The text model reads about 256 tokens, so the rest of a long description is unused
        "description": raw["About the game"].fillna("").astype(str).str.slice(0, 600),
        "tags": tags,
        "release_year": released.dt.year.fillna(0).astype(np.int16),
        "header_image": raw["Header image"].fillna("").astype(str),
    })
    # Steam has duplicate entries for a few games; keep the one people actually review
    games = games.sort_values("user_reviews", ascending=False).drop_duplicates(["title", "date_release"])
    return games.sort_values("app_id").reset_index(drop=True)


def main(csv_path: str) -> None:
    games = build_catalog(csv_path)
    print(f"{len(games):,} games, newest released {games.date_release.max():%d %b %Y}")

    games.to_parquet(GAMES_FEATURES_PATH, index=False)
    np.save(POPULARITY_SCORES_PATH, compute_popularity_scores(games))
    with open(GAME_ID_MAP_PATH, "wb") as f:
        pickle.dump({int(a): i for i, a in enumerate(games.app_id)}, f, protocol=pickle.HIGHEST_PROTOCOL)
    build_embeddings(force=True)


if __name__ == "__main__":
    main(sys.argv[1])
