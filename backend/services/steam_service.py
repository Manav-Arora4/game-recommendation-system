"""
Steam Service
==============
Wraps the Steam Web API for profile info, owned games, and playtime.
Handles OpenID verification and JWT issuance.
"""

import hashlib
import logging
import re
import time
import urllib.parse
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple

import httpx
from jose import jwt

from backend.config import get_settings

log = logging.getLogger(__name__)
settings = get_settings()


# ─── Steam OpenID ─────────────────────────────────────────────────────────────

STEAM_OPENID_ENDPOINT = "https://steamcommunity.com/openid/login"
STEAM_ID_REGEX = re.compile(r"https://steamcommunity\.com/openid/id/(\d{17})")

# Steam's signature must cover these, or their values can't be trusted
REQUIRED_SIGNED_FIELDS = {"op_endpoint", "return_to", "claimed_id", "identity", "response_nonce"}


def build_steam_login_url(return_url: str) -> str:
    """
    Construct the Steam OpenID redirect URL.
    The user is sent here, logs in on Steam, then redirected back to return_url.
    """
    params = {
        "openid.ns": "http://specs.openid.net/auth/2.0",
        "openid.mode": "checkid_setup",
        "openid.return_to": return_url,
        # Steam requires return_to to be inside the realm, so take it from the callback itself
        "openid.realm": "{0.scheme}://{0.netloc}".format(urllib.parse.urlsplit(return_url)),
        "openid.identity": "http://specs.openid.net/auth/2.0/identifier_select",
        "openid.claimed_id": "http://specs.openid.net/auth/2.0/identifier_select",
    }
    return f"{STEAM_OPENID_ENDPOINT}?{urllib.parse.urlencode(params)}"


async def verify_steam_openid(params: Dict[str, str], return_to: str) -> Optional[str]:
    """
    Verify the Steam OpenID callback and return the Steam ID.

    Steam sends the user back with signed OpenID params. We verify
    the signature by POSTing back to Steam with mode=check_authentication.

    Returns:
        steam_id string (e.g. "76561198012345678") if valid, None otherwise.
    """
    # A response Steam issued for a different site is genuine but must not log anyone in here.
    # The scheme is ignored because a proxy may terminate HTTPS in front of the app.
    def without_scheme(url: str) -> str:
        return url.split("://", 1)[-1]

    claimed_id = params.get("openid.claimed_id", "")
    match = STEAM_ID_REGEX.fullmatch(claimed_id)
    if (
        not match
        or params.get("openid.identity") != claimed_id
        or params.get("openid.mode") != "id_res"
        or params.get("openid.op_endpoint") != STEAM_OPENID_ENDPOINT
        or without_scheme(params.get("openid.return_to", "")) != without_scheme(return_to)
        or not REQUIRED_SIGNED_FIELDS <= set(params.get("openid.signed", "").split(","))
    ):
        log.warning("Steam OpenID: response rejected before verification")
        return None

    # Build verification request
    check_params = dict(params)
    check_params["openid.mode"] = "check_authentication"

    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            resp = await client.post(STEAM_OPENID_ENDPOINT, data=check_params)
            resp.raise_for_status()
        except httpx.HTTPError as e:
            log.error(f"Steam OpenID verification failed: {e}")
            return None

    if "is_valid:true" not in resp.text:
        log.warning("Steam OpenID: is_valid=false in response")
        return None

    return match.group(1)


# ─── Steam Web API ────────────────────────────────────────────────────────────

async def get_player_summary(steam_id: str) -> Optional[Dict[str, Any]]:
    """
    Fetch Steam profile information for a user.

    Returns dict with: personaname, avatarfull, profileurl, loccountrycode, etc.
    Returns None if the API call fails or the profile is private.
    """
    if not settings.STEAM_API_KEY:
        log.warning("No STEAM_API_KEY configured — returning mock profile.")
        return {
            "personaname": f"Steam User {steam_id[-4:]}",
            "avatarfull": "",
            "profileurl": f"https://steamcommunity.com/profiles/{steam_id}",
            "loccountrycode": "",
        }

    url = f"{settings.STEAM_API_BASE}/ISteamUser/GetPlayerSummaries/v2/"
    params = {"key": settings.STEAM_API_KEY, "steamids": steam_id}

    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            resp = await client.get(url, params=params)
            resp.raise_for_status()
            data = resp.json()
            players = data.get("response", {}).get("players", [])
            return players[0] if players else None
        except Exception as e:
            log.error(f"Steam GetPlayerSummaries failed: {e}")
            return None


async def resolve_steam_id(raw_input: str) -> Optional[str]:
    """
    Resolve any Steam identifier to a 64-bit numeric Steam ID.

    Accepts:
    - Numeric Steam ID:             "76561198028113470"
    - Full profile URL (ID64):      "https://steamcommunity.com/profiles/76561198028113470"
    - Full vanity URL:              "https://steamcommunity.com/id/totembtw/"
    - Vanity username:              "totembtw"

    Returns the numeric Steam ID string or None if resolution fails.
    """
    raw = raw_input.strip().rstrip("/")
    log.info(f"resolve_steam_id called with: '{raw}'")

    # Map demo / recruiter keywords to valid demo Steam ID
    if raw.lower() in ("demo", "demo_user", "recruiter", "guest"):
        log.info("Demo user requested — mapping to demo Steam ID 76561198028113470")
        return "76561198028113470"

    # Extract from profile URL with numeric ID
    numeric_match = re.search(r"steamcommunity\.com/profiles/(\d{17})", raw)
    if numeric_match:
        log.info(f"Matched numeric profile URL: {numeric_match.group(1)}")
        return numeric_match.group(1)

    # Extract vanity name from URL like steamcommunity.com/id/totembtw
    vanity_match = re.search(r"steamcommunity\.com/id/([^/]+)", raw)
    vanity_name = vanity_match.group(1) if vanity_match else None

    # If input is already a pure 17-digit numeric ID, return it directly
    if re.fullmatch(r"\d{17}", raw):
        log.info(f"Input is a raw 17-digit Steam ID: {raw}")
        return raw

    # Treat remaining input as a vanity name if no URL was given
    if vanity_name is None:
        vanity_name = raw

    log.info(f"Resolving vanity name: '{vanity_name}'")

    # Resolve vanity name via Steam API
    if not settings.STEAM_API_KEY:
        log.warning("No STEAM_API_KEY — cannot resolve vanity URL.")
        return None

    url = f"{settings.STEAM_API_BASE}/ISteamUser/ResolveVanityURL/v1/"
    params = {"key": settings.STEAM_API_KEY, "vanityurl": vanity_name}

    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            resp = await client.get(url, params=params)
            log.info(f"ResolveVanityURL response status: {resp.status_code}")
            resp.raise_for_status()
            data = resp.json()
            response = data.get("response", {})
            if response.get("success") == 1:
                log.info(f"Resolved vanity '{vanity_name}' to Steam ID: {response['steamid']}")
                return response["steamid"]
            log.warning(f"ResolveVanityURL failed for '{vanity_name}': {response}")
            return None
        except Exception as e:
            log.error(f"ResolveVanityURL request failed: {e}")
            return None


async def get_owned_games(steam_id: str) -> List[Dict[str, Any]]:
    """
    Fetch the user's owned games with playtime data.

    Returns list of dicts: {appid, name, playtime_forever, playtime_2weeks}.
    playtime_forever and playtime_2weeks are in MINUTES.

    Note: Private profiles return an empty list — we handle this gracefully.
    """
    if not settings.STEAM_API_KEY:
        log.warning("No STEAM_API_KEY — returning empty library.")
        return []

    url = f"{settings.STEAM_API_BASE}/IPlayerService/GetOwnedGames/v1/"
    params = {
        "key": settings.STEAM_API_KEY,
        "steamid": steam_id,
        "include_appinfo": 1,
        "include_played_free_games": 1,
    }

    async with httpx.AsyncClient(timeout=15.0) as client:
        try:
            resp = await client.get(url, params=params)
            resp.raise_for_status()
            data = resp.json()
            return data.get("response", {}).get("games", [])
        except Exception as e:
            log.error(f"Steam GetOwnedGames failed for {steam_id}: {e}")
            return []


async def get_recently_played(steam_id: str, count: int = 10) -> List[Dict[str, Any]]:
    """Fetch recently played games (last 2 weeks)."""
    if not settings.STEAM_API_KEY:
        return []

    url = f"{settings.STEAM_API_BASE}/IPlayerService/GetRecentlyPlayedGames/v1/"
    params = {
        "key": settings.STEAM_API_KEY,
        "steamid": steam_id,
        "count": count,
    }

    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            resp = await client.get(url, params=params)
            resp.raise_for_status()
            return resp.json().get("response", {}).get("games", [])
        except Exception as e:
            log.error(f"Steam GetRecentlyPlayedGames failed: {e}")
            return []


# ─── JWT ──────────────────────────────────────────────────────────────────────

def create_access_token(steam_id: str, user_uuid: str) -> Tuple[str, int]:
    """
    Create a signed JWT containing the user's Steam ID and internal UUID.

    Returns:
        (token_string, expires_in_seconds)
    """
    expires_in = settings.JWT_EXPIRE_MINUTES * 60
    expire = datetime.now(timezone.utc) + timedelta(seconds=expires_in)

    payload = {
        "sub": str(user_uuid),
        "steam_id": steam_id,
        "exp": expire,
        "iat": datetime.now(timezone.utc),
    }

    token = jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    return token, expires_in


def decode_access_token(token: str) -> Optional[Dict[str, Any]]:
    """Decode and verify a JWT. Returns payload dict or None if invalid/expired."""
    try:
        return jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
        )
    except Exception:
        return None
