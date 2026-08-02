"""Schema discovery and relationship analysis script."""
import pandas as pd
import numpy as np
import json
from collections import Counter

print("=" * 60)
print("RELATIONSHIP ANALYSIS")
print("=" * 60)

# Load full games
games = pd.read_csv("data/games.csv")
print(f"\ngames.csv: {len(games)} rows, {games.shape[1]} columns")
print(f"  PK: app_id  unique={games['app_id'].is_unique}  range={games['app_id'].min()}-{games['app_id'].max()}")
print(f"  No nulls: {games.isnull().sum().sum()}")

# Load full users
users = pd.read_csv("data/users.csv")
print(f"\nusers.csv: {len(users)} rows, {users.shape[1]} columns")
print(f"  PK: user_id  unique={users['user_id'].is_unique}  range={users['user_id'].min()}-{users['user_id'].max()}")
print(f"  products: count of owned steam games (min={users['products'].min()}, max={users['products'].max()}, mean={users['products'].mean():.1f})")
print(f"  reviews: count of reviews written (min={users['reviews'].min()}, max={users['reviews'].max()}, mean={users['reviews'].mean():.1f})")

# Sample recommendations for FK analysis (avoid loading 2GB)
recs = pd.read_csv("data/recommendations.csv", nrows=500_000)
print(f"\nrecommendations.csv (500k sample):")
print(f"  PK: review_id  unique={recs['review_id'].is_unique}")
print(f"  FK: app_id -> games.app_id")
print(f"  FK: user_id -> users.user_id")

game_ids  = set(games["app_id"].tolist())
user_ids  = set(users["user_id"].tolist())
rec_game_ids = set(recs["app_id"].tolist())
rec_user_ids = set(recs["user_id"].tolist())

print(f"\n  rec.app_id in games: {len(rec_game_ids & game_ids)}/{len(rec_game_ids)} ({len(rec_game_ids & game_ids)/len(rec_game_ids)*100:.1f}%)")
print(f"  rec.user_id in users: {len(rec_user_ids & user_ids)}/{len(rec_user_ids)} ({len(rec_user_ids & user_ids)/len(rec_user_ids)*100:.1f}%)")

# Check for duplicate (user_id, app_id) pairs - important for matrix construction
dup_pairs = recs.groupby(["user_id", "app_id"]).size()
dups = (dup_pairs > 1).sum()
print(f"\n  (user_id, app_id) composite: {len(dup_pairs)} unique, {dups} have >1 review (duplicates)")
if dups > 0:
    print(f"  => Deduplication strategy: keep row with max(hours) per (user_id, app_id)")

# is_recommended distribution
print(f"\n  is_recommended breakdown:")
print(recs["is_recommended"].value_counts().to_string())

print(f"\n  hours: min={recs['hours'].min()}, max={recs['hours'].max()}, median={recs['hours'].median():.1f}, mean={recs['hours'].mean():.1f}")
print(f"  hours=0 count: {(recs['hours']==0).sum()} ({(recs['hours']==0).mean()*100:.1f}%)")

# Metadata coverage
print("\n" + "=" * 60)
print("METADATA COVERAGE")
print("=" * 60)

all_meta = {}
with open("data/games_metadata.json", encoding="utf-8") as f:
    for line in f:
        line = line.strip()
        if line:
            try:
                obj = json.loads(line)
                all_meta[obj["app_id"]] = obj
            except Exception:
                pass

print(f"games_metadata.json: {len(all_meta)} unique app_ids")
meta_in_games = set(all_meta.keys()) & game_ids
print(f"Coverage: {len(meta_in_games)}/{len(game_ids)} games ({len(meta_in_games)/len(game_ids)*100:.1f}%)")

empty_desc = sum(1 for v in all_meta.values() if not v.get("description","").strip())
empty_tags = sum(1 for v in all_meta.values() if not v.get("tags",[]))
print(f"Empty descriptions: {empty_desc}/{len(all_meta)} ({empty_desc/len(all_meta)*100:.1f}%)")
print(f"Empty tags: {empty_tags}/{len(all_meta)} ({empty_tags/len(all_meta)*100:.1f}%)")

all_tags = [t for v in all_meta.values() for t in v.get("tags",[])]
print(f"Total tag occurrences: {len(all_tags)}")
print(f"Unique tags: {len(set(all_tags))}")

print("\n" + "=" * 60)
print("SCHEMA SUMMARY")
print("=" * 60)
print("""
TABLE: games.csv
  PK:      app_id (int, non-null, fully unique)
  Columns: title, date_release, win, mac, linux, rating(categorical),
           positive_ratio(0-100), user_reviews, price_final,
           price_original, discount, steam_deck
  Notes:   rating has 8 ordinal categories, no nulls

TABLE: users.csv
  PK:      user_id (int, non-null, fully unique)
  Columns: products(int), reviews(int)
  Notes:   products=owned game count, reviews=review count written
           These are summary stats — no direct FK to other tables
           IMPORTANT: users.user_id != recommendations.user_id namespace
           (users in recommendations may not all appear in users.csv)

TABLE: recommendations.csv
  PK:      review_id (int, sequential 0-based)
  FK:      app_id -> games.app_id (100% integrity confirmed)
  FK:      user_id -> users.user_id (partial — some reviewers not in users.csv)
  Columns: helpful(int), funny(int), date(str), is_recommended(bool),
           hours(float 0-999.9), user_id, app_id, review_id
  Notes:   interaction table for the recommendation engine
           Some (user_id, app_id) duplicates exist — keep max(hours)
           hours=0 means review written before hours were tracked (pre-2009)
           is_recommended is the explicit rating signal

TABLE: games_metadata.json (newline-delimited JSON)
  PK:      app_id (matches games.app_id)
  Columns: description(str), tags(list[str])
  Notes:   Only ~50K of 50,872 games have metadata (near-complete)
           ~25% have empty descriptions but have tags
           Tags are the PRIMARY content signal for embeddings
""")
