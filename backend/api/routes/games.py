"""
Games Routes
=============
GET  /games/search       → full-text + filter search
GET  /games/{app_id}     → game detail
GET  /games/tags         → all available tags
GET  /games/top-today    → well-reviewed games from Steam's daily most-played chart
GET  /games/{app_id}/banner → redirect to a wide, high-resolution image
"""

import hashlib
import logging
import time
from typing import List, Optional

import httpx
import pandas as pd
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import RedirectResponse

from backend.cache.redis_client import cache_get, cache_set, get_redis, search_cache_key
from backend.schemas.schemas import GameDetail, GameSearchRequest, GameSearchResponse, GameSearchResult
from backend.config import get_settings
from backend.services.artwork_service import generate_steam_artwork_urls
from ml.ranking import weighted_rating

log = logging.getLogger(__name__)
router = APIRouter()
settings = get_settings()


def _get_games_df(request: Request) -> Optional[pd.DataFrame]:
    """Get the games DataFrame from the recommender's in-memory state."""
    try:
        rec = request.app.state.get_recommender()
        return rec._games_df
    except Exception:
        return None


@router.get("/search", response_model=GameSearchResponse, summary="Search game catalog")
async def search_games(
    request: Request,
    q: str = Query(default="", description="Title search query"),
    tags: Optional[List[str]] = Query(default=None, description="Filter by tags"),
    min_positive_ratio: Optional[float] = Query(default=None, ge=0, le=100),
    max_price: Optional[float] = Query(default=None, ge=0),
    rating: Optional[str] = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    redis=Depends(get_redis),
):
    """
    Search the game catalog with optional filters.
    Results are ordered by popularity score (descending).
    """
    gdf = _get_games_df(request)
    if gdf is None:
        raise HTTPException(status_code=503, detail="Game catalog not yet loaded.")

    # Build cache key from all filter params
    filter_hash = hashlib.md5(
        f"{q}|{tags}|{min_positive_ratio}|{max_price}|{rating}|{page}|{page_size}".encode()
    ).hexdigest()[:12]
    cache_key = f"search:v1:{filter_hash}"

    cached = await cache_get(cache_key, redis)
    if cached:
        return GameSearchResponse(**cached)

    # Narrow down with a mask and copy only the page that is returned:
    # copying the whole catalog per request does not fit in a 512 MB server
    keep = pd.Series(True, index=gdf.index)

    # Text search on title
    if q.strip():
        keep &= gdf["title"].str.contains(q.strip(), case=False, na=False, regex=False)

    # Tag filter
    if tags:
        keep &= gdf["tags"].map(lambda have: isinstance(have, list) and all(t in have for t in tags))

    # Numeric filters
    if min_positive_ratio is not None:
        keep &= gdf["positive_ratio"] >= min_positive_ratio
    if max_price is not None:
        keep &= gdf["price_final"] <= max_price
    if rating:
        keep &= gdf["rating"] == rating

    total = int(keep.sum())
    total_pages = max(1, (total + page_size - 1) // page_size)

    # Best rated first, allowing for how many people reviewed each game
    scores = weighted_rating(gdf[["positive_ratio", "user_reviews"]])[keep]
    start = (page - 1) * page_size
    page_df = gdf.loc[scores.sort_values(ascending=False).index[start: start + page_size]]

    results = []
    for _, row in page_df.iterrows():
        aid = int(row["app_id"])
        results.append(GameSearchResult(
            app_id=aid,
            title=str(row.get("title", "")),
            rating=str(row.get("rating", "")) or None,
            positive_ratio=float(row.get("positive_ratio", 0)) or None,
            price_final=float(row.get("price_final", 0)),
            tags=row.get("tags", []) if isinstance(row.get("tags"), list) else [],
            artwork=generate_steam_artwork_urls(aid),
        ))

    response = GameSearchResponse(
        results=results,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )

    # Cache for 10 minutes
    await cache_set(cache_key, response.model_dump(), redis, ttl=600)
    return response


_CHART_URL = "https://api.steampowered.com/ISteamChartsService/GetMostPlayedGames/v1/"
_chart: dict = {"at": 0.0, "ids": []}


async def _most_played_today() -> List[int]:
    """Steam's daily chart, fetched at most once an hour. Keeps the last one if Steam fails."""
    if time.time() - _chart["at"] > 3600:
        try:
            async with httpx.AsyncClient(timeout=8) as client:
                res = await client.get(_CHART_URL)
                res.raise_for_status()
                _chart["ids"] = [r["appid"] for r in res.json()["response"]["ranks"]]
                _chart["at"] = time.time()
        except Exception as exc:
            log.warning("Steam chart unavailable: %s", exc)
    return _chart["ids"]


@router.get("/top-today", summary="Well-reviewed games people are playing today")
async def top_today(request: Request, limit: int = Query(default=8, ge=1, le=30)):
    gdf = _get_games_df(request)
    if gdf is None:
        raise HTTPException(status_code=503, detail="Game catalog not yet loaded.")

    good = gdf[(gdf["user_reviews"] >= 5000) & (gdf["positive_ratio"] >= 80)].set_index("app_id", drop=False)
    ids = [i for i in await _most_played_today() if i in good.index][:limit]
    source = "today" if ids else "catalog"
    if len(ids) < limit:
        best = weighted_rating(good).sort_values(ascending=False).index
        ids += [i for i in best if i not in ids][: limit - len(ids)]

    return {
        "source": source,
        "results": [
            {
                "app_id": int(i),
                "title": str(good.at[i, "title"]),
                "positive_ratio": float(good.at[i, "positive_ratio"]),
                "user_reviews": int(good.at[i, "user_reviews"]),
                "tags": list(good.at[i, "tags"])[:3],
            }
            for i in ids
        ],
    }


@router.get("/tags", summary="Get all available tags")
async def get_all_tags(request: Request, redis=Depends(get_redis)):
    """Returns all 441 unique tags discovered in the dataset."""
    cached = await cache_get("tags:v1:all", redis)
    if cached:
        return cached

    gdf = _get_games_df(request)
    if gdf is None:
        raise HTTPException(status_code=503, detail="Game catalog not yet loaded.")

    all_tags = set()
    for tags in gdf["tags"].dropna():
        if isinstance(tags, list):
            all_tags.update(tags)

    result = {"tags": sorted(all_tags), "total": len(all_tags)}
    await cache_set("tags:v1:all", result, redis, ttl=86400)  # 24h
    return result


# Steam only allows 200 store lookups per 5 minutes, so remember the answers
_banners: dict[int, Optional[str]] = {}


async def _find_banner(app_id: int) -> Optional[str]:
    """A 1920px screenshot from the Steam store, for games with no hero art (most DLC)."""
    if app_id not in _banners:
        try:
            async with httpx.AsyncClient(timeout=8) as client:
                res = await client.get(
                    "https://store.steampowered.com/api/appdetails", params={"appids": app_id}
                )
                res.raise_for_status()
                data = res.json()[str(app_id)].get("data") or {}
        except Exception as exc:
            log.warning("Banner lookup failed for %s: %s", app_id, exc)
            return None  # not remembered, so it is tried again later
        shots = data.get("screenshots") or []
        _banners[app_id] = shots[0].get("path_full") if shots else data.get("background_raw")
    return _banners[app_id]


@router.get("/{app_id}/banner", summary="Wide artwork for a game")
async def get_banner(app_id: int, request: Request):
    gdf = _get_games_df(request)
    # Catalog games only, so this cannot be used to spend the Steam lookup limit on any id
    if gdf is None or not (gdf["app_id"] == app_id).any():
        raise HTTPException(status_code=404, detail="Unknown game")
    url = await _find_banner(app_id)
    if not url:
        raise HTTPException(status_code=404, detail="No banner for this game")
    return RedirectResponse(url, headers={"Cache-Control": "public, max-age=86400"})


# Covers for games outside the catalog (a player's newest library entries)
_covers: dict[int, str] = {}
_cover_lookups: list[float] = []
COVER_LOOKUPS_PER_5_MIN = 100  # half of Steam's allowance, so banners keep the rest
MAX_REMEMBERED_COVERS = 5000


async def _find_cover(app_id: int) -> str:
    if app_id in _covers:
        return _covers[app_id]
    now = time.time()
    _cover_lookups[:] = [t for t in _cover_lookups if now - t < 300]
    if len(_cover_lookups) >= COVER_LOOKUPS_PER_5_MIN:
        return ""
    _cover_lookups.append(now)
    try:
        async with httpx.AsyncClient(timeout=8) as client:
            res = await client.get(
                "https://store.steampowered.com/api/appdetails",
                params={"appids": app_id, "filters": "basic"},
            )
            res.raise_for_status()
            data = res.json()[str(app_id)].get("data") or {}
    except Exception as exc:
        log.warning("Cover lookup failed for %s: %s", app_id, exc)
        return ""  # not remembered, so it is tried again later
    if len(_covers) >= MAX_REMEMBERED_COVERS:
        _covers.clear()
    _covers[app_id] = data.get("header_image") or ""
    return _covers[app_id]


@router.get("/{app_id}/header", summary="Cover image for a game")
async def get_header(app_id: int, request: Request):
    """Newer games keep their art at addresses that cannot be worked out from the app id."""
    gdf = _get_games_df(request)
    url = ""
    if gdf is not None and "header_image" in gdf:
        match = gdf.loc[gdf["app_id"] == app_id, "header_image"]
        url = str(match.iloc[0]) if len(match) else await _find_cover(app_id)
    if not url.startswith("https://"):
        raise HTTPException(status_code=404, detail="No cover for this game")
    return RedirectResponse(url, headers={"Cache-Control": "public, max-age=86400"})


@router.get("/{app_id}", response_model=GameDetail, summary="Get game detail")
async def get_game(
    app_id: int,
    request: Request,
    redis=Depends(get_redis),
):
    """Returns full game detail including metadata (tags, description)."""
    cache_key = f"game:v1:{app_id}"
    cached = await cache_get(cache_key, redis)
    if cached:
        return GameDetail(**cached)

    gdf = _get_games_df(request)
    if gdf is None:
        raise HTTPException(status_code=503, detail="Game catalog not yet loaded.")

    rows = gdf[gdf["app_id"] == app_id]
    if rows.empty:
        raise HTTPException(status_code=404, detail=f"Game {app_id} not found")

    row = rows.iloc[0]
    detail = GameDetail(
        app_id=int(row["app_id"]),
        title=str(row.get("title", "")),
        date_release=str(row.get("date_release", "")) or None,
        win=bool(row.get("win", True)),
        mac=bool(row.get("mac", False)),
        linux=bool(row.get("linux", False)),
        steam_deck=bool(row.get("steam_deck", False)),
        rating=str(row.get("rating", "")) or None,
        positive_ratio=float(row.get("positive_ratio", 0)) or None,
        user_reviews=int(row.get("user_reviews", 0)) or None,
        price_final=float(row.get("price_final", 0)),
        price_original=float(row.get("price_original", 0)),
        discount=float(row.get("discount", 0)),
        description=str(row.get("description", "")) or None,
        tags=row.get("tags", []) if isinstance(row.get("tags"), list) else [],
        artwork=generate_steam_artwork_urls(app_id),
    )

    await cache_set(cache_key, detail.model_dump(), redis, ttl=3600)
    return detail
