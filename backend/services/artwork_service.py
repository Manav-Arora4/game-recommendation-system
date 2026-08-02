"""
Steam Artwork Service
=====================
Generates, resolves, and caches Steam CDN artwork URLs for games using standard
Steam CDN path conventions.

Artwork Types:
  - header: 460x215 header image (Recommendation Cards)
  - capsule: 616x353 capsule image (Search Results Grid)
  - library: 600x900 vertical poster (Library Cards)
  - hero: 1920x620 banner (Game Details & Hero Carousel)
  - logo: Transparent PNG logo overlay

Fallback Cascade:
  hero -> header -> capsule -> placeholder SVG
"""

import logging
from typing import Dict, Optional

logger = logging.getLogger(__name__)

# Fallback SVG data URI placeholder
PLACEHOLDER_ARTWORK = "data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='460' height='215' viewBox='0 0 460 215'><rect width='100%' height='100%' fill='%23171a21'/><text x='50%' y='50%' fill='%2366c0f4' font-family='sans-serif' font-size='16' text-anchor='middle' dy='.3em'>Steam Artwork</text></svg>"

# In-memory LRU cache to minimize Redis overhead
_artwork_cache: Dict[int, Dict[str, str]] = {}


def generate_steam_artwork_urls(app_id: int) -> Dict[str, str]:
    """
    Generate all Steam CDN artwork URLs for a given AppID.
    """
    if app_id in _artwork_cache:
        return _artwork_cache[app_id]

    base = f"https://cdn.cloudflare.steamstatic.com/steam/apps/{app_id}"

    artwork = {
        "header": f"{base}/header.jpg",
        "capsule": f"{base}/capsule_616x353.jpg",
        "library": f"{base}/library_600x900.jpg",
        "hero": f"{base}/library_hero.jpg",
        "logo": f"{base}/logo.png",
        "placeholder": PLACEHOLDER_ARTWORK,
    }

    _artwork_cache[app_id] = artwork
    return artwork


def get_fallback_chain(artwork_type: str, artwork: Dict[str, str]) -> list[str]:
    """
    Returns an ordered fallback URL list for an artwork type.
    """
    placeholder = artwork.get("placeholder", PLACEHOLDER_ARTWORK)
    
    if artwork_type == "hero":
        return [artwork["hero"], artwork["header"], artwork["capsule"], placeholder]
    elif artwork_type == "library":
        return [artwork["library"], artwork["capsule"], artwork["header"], placeholder]
    elif artwork_type == "capsule":
        return [artwork["capsule"], artwork["header"], placeholder]
    elif artwork_type == "logo":
        return [artwork["logo"], placeholder]
    else:  # header (default)
        return [artwork["header"], artwork["capsule"], placeholder]
