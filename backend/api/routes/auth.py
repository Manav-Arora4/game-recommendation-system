"""
Authentication Routes
======================
Steam OpenID login flow:
  1. GET  /auth/steam/login        → redirect URL to Steam
  2. GET  /auth/steam/callback     → Steam redirects here after login → returns JWT
"""

import logging
import secrets
from datetime import datetime, timezone
from urllib.parse import urlencode, urlparse

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from backend.database import get_db
from backend.models.models import User, SteamLibraryEntry
from backend.schemas.schemas import SteamLoginURL, TokenResponse
from backend.services.steam_service import (
    build_steam_login_url,
    create_access_token,
    get_owned_games,
    get_player_summary,
    verify_steam_openid,
    resolve_steam_id,
)
from backend.config import get_settings

LIVE_SITE = "https://recommender.manavarora.dev"

log = logging.getLogger(__name__)
router = APIRouter()
settings = get_settings()


def _callback_url(request: Request) -> str:
    base = settings.BACKEND_URL or settings.RENDER_EXTERNAL_URL or str(request.base_url)
    return base.rstrip("/") + "/auth/steam/callback"


@router.get("/steam/login", response_model=SteamLoginURL, summary="Get Steam login URL")
async def steam_login(request: Request):
    """
    Returns the Steam OpenID login URL.
    The frontend redirects the user to this URL.
    After Steam authentication, the user is returned to /auth/steam/callback.
    """
    login_url = build_steam_login_url(return_url=_callback_url(request))
    return SteamLoginURL(url=login_url)


@router.get("/steam/callback", summary="Steam OpenID callback")
async def steam_callback(
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """
    Steam redirects here after the user authenticates.
    We verify the OpenID signature, fetch the Steam profile,
    upsert the user in our DB, and issue a JWT.

    Then we redirect to the frontend with the token in the URL fragment.
    """
    params = dict(request.query_params)

    # Verify with Steam
    steam_id = await verify_steam_openid(params, _callback_url(request))
    if not steam_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Steam authentication failed",
        )

    # Fetch Steam profile
    profile = await get_player_summary(steam_id) or {}

    # Upsert user in database
    result = await db.execute(select(User).where(User.steam_id == steam_id))
    user = result.scalar_one_or_none()

    if user is None:
        user = User(
            steam_id=steam_id,
            username=profile.get("personaname"),
            avatar_url=profile.get("avatarfull"),
            profile_url=profile.get("profileurl"),
            country_code=profile.get("loccountrycode"),
        )
        db.add(user)
    else:
        # Update profile info on every login
        user.username    = profile.get("personaname", user.username)
        user.avatar_url  = profile.get("avatarfull",  user.avatar_url)
        user.profile_url = profile.get("profileurl",  user.profile_url)
        user.country_code = profile.get("loccountrycode", user.country_code)

    await db.commit()
    await db.refresh(user)

    # Issue JWT
    token, expires_in = create_access_token(steam_id, str(user.id))

    # Redirect to frontend root URL with token in hash
    frontend_url = _frontend_url()
    redirect_url = f"{frontend_url}/#token={token}&expires_in={expires_in}"
    return RedirectResponse(url=redirect_url, status_code=302)


def _frontend_url() -> str:
    url = settings.FRONTEND_URL
    if not url:
        url = settings.STEAM_REALM
        # On Render the realm is the API itself, which has no page to return to
        if (urlparse(url).hostname or "").endswith(".onrender.com"):
            url = LIVE_SITE
    return url.rstrip("/")


from pydantic import BaseModel

class SteamIDConnectRequest(BaseModel):
    steam_id: str

@router.post("/steam/connect_id", response_model=TokenResponse, summary="Try a Steam profile as a guest")
async def connect_steam_id(
    body: SteamIDConnectRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    A Steam ID is public and proves nothing about who is asking, so this never
    signs in to that person's account. It creates a separate guest account and
    copies the profile's public library into it. Only Steam sign-in
    (/auth/steam/callback) reaches an account that belongs to a Steam ID.
    """
    raw_id = body.steam_id.strip()
    if not raw_id:
        raise HTTPException(status_code=400, detail="Steam ID cannot be empty.")

    # Resolve vanity URLs, profile URLs, or numeric IDs to a real 64-bit Steam ID
    steam_id = await resolve_steam_id(raw_id)
    if not steam_id:
        raise HTTPException(
            status_code=400,
            detail="Could not resolve Steam ID. Try entering your numeric Steam ID (e.g. 76561198028113470) or vanity name (e.g. totembtw)."
        )

    profile = await get_player_summary(steam_id) or {}

    # "g" + 18 hex characters: fits the column and can't collide with a numeric Steam ID
    user = User(
        steam_id=f"g{secrets.token_hex(9)}",
        username=profile.get("personaname") or f"Player {steam_id[-4:]}",
        avatar_url=profile.get("avatarfull"),
        profile_url=profile.get("profileurl") or f"https://steamcommunity.com/profiles/{steam_id}",
        country_code=profile.get("loccountrycode"),
    )
    db.add(user)
    await db.flush()

    db.add_all(
        SteamLibraryEntry(
            user_id=user.id,
            app_id=g["appid"],
            game_name=g.get("name"),
            playtime_forever=g.get("playtime_forever", 0),
            playtime_2weeks=g.get("playtime_2weeks"),
        )
        for g in await get_owned_games(steam_id)
        if "appid" in g
    )
    await db.commit()

    token, expires_in = create_access_token(user.steam_id, str(user.id))
    return TokenResponse(access_token=token, token_type="bearer", expires_in=expires_in)


@router.post("/logout", summary="Logout (client-side token discard)")
async def logout():
    """
    JWT is stateless — logout is handled client-side by discarding the token.
    This endpoint exists for API completeness and future token blacklisting.
    """
    return {"message": "Logged out successfully. Discard your token."}
