"""
Regression tests: list-typed tags, recommendation cache invalidation, and login.
No network, Redis or Postgres needed.
"""

import asyncio
import fnmatch
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from backend.api.routes import auth
from backend.api.deps import get_recommender
from backend.cache.redis_client import cache_delete_recs
from backend.config import Settings, get_settings
from backend.database import Base, get_db
from backend.main import app
from backend.models.models import User
from backend.services import steam_service
from ml.tags import with_list_tags

VICTIM = "76561198000000001"


# ─── Tags ─────────────────────────────────────────────────────────────────────

def test_tags_are_lists_after_reading_parquet(tmp_path):
    path = tmp_path / "games.parquet"
    pd.DataFrame({"app_id": [1], "tags": [["RPG", "Indie"]]}).to_parquet(path, engine="pyarrow")
    df = with_list_tags(pd.read_parquet(path, engine="pyarrow"))
    assert df["tags"].iloc[0] == ["RPG", "Indie"]
    assert isinstance(df["tags"].iloc[0], list)


# ─── Cache ────────────────────────────────────────────────────────────────────

class FakeRedis:
    def __init__(self, keys):
        self.keys = set(keys)

    async def scan_iter(self, match):
        for key in [k for k in self.keys if fnmatch.fnmatchcase(k, match)]:
            yield key

    async def delete(self, key):
        self.keys.discard(key)


def test_invalidation_clears_every_page_of_one_user_only():
    redis = FakeRedis({"recs:v2:1:off:0", "recs:v2:1:off:20", "recs:v2:12:off:0"})
    asyncio.run(cache_delete_recs("1", redis))
    assert redis.keys == {"recs:v2:12:off:0"}


# ─── Login ────────────────────────────────────────────────────────────────────

@pytest.fixture
def client(tmp_path, monkeypatch):
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'test.db'}")
    sessions = async_sessionmaker(engine, expire_on_commit=False)

    async def setup():
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        async with sessions() as db:
            db.add(User(steam_id=VICTIM, username="victim"))
            await db.commit()

    async def override_db():
        async with sessions() as db:
            yield db

    async def resolve(raw):
        return VICTIM

    async def summary(steam_id):
        return {"personaname": "victim"}

    async def owned(steam_id):
        return [{"appid": 620, "name": "Portal 2", "playtime_forever": 600}]

    asyncio.run(setup())
    monkeypatch.setattr(auth, "resolve_steam_id", resolve)
    monkeypatch.setattr(auth, "get_player_summary", summary)
    monkeypatch.setattr(auth, "get_owned_games", owned)
    app.dependency_overrides[get_db] = override_db
    yield TestClient(app)
    app.dependency_overrides.clear()
    asyncio.run(engine.dispose())


def test_connect_by_id_gives_a_guest_not_the_owners_account(client):
    token = client.post("/auth/steam/connect_id", json={"steam_id": VICTIM}).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    user = client.get("/user", headers=headers).json()
    assert user["steam_id"] != VICTIM and user["steam_id"].startswith("g")

    library = client.get("/user/library", headers=headers).json()
    assert [g["app_id"] for g in library] == [620]

    sync = client.post("/sync", headers=headers)
    assert sync.status_code == 200 and sync.json()["games_synced"] == 1


RETURN_TO = "https://api.example.com/auth/steam/callback"


def openid_params(**changes):
    claimed = f"https://steamcommunity.com/openid/id/{VICTIM}"
    params = {
        "openid.mode": "id_res",
        "openid.op_endpoint": steam_service.STEAM_OPENID_ENDPOINT,
        "openid.return_to": RETURN_TO,
        "openid.claimed_id": claimed,
        "openid.identity": claimed,
        "openid.signed": "signed,op_endpoint,claimed_id,identity,return_to,response_nonce,assoc_handle",
    }
    params.update(changes)
    return params


@pytest.fixture
def steam_says_valid(monkeypatch):
    class Response:
        text = "ns:http://specs.openid.net/auth/2.0\nis_valid:true\n"

        def raise_for_status(self):
            pass

    async def post(self, url, data):
        return Response()

    monkeypatch.setattr(steam_service.httpx.AsyncClient, "post", post)


def verify(params):
    return asyncio.run(steam_service.verify_steam_openid(params, RETURN_TO))


def test_genuine_steam_response_is_accepted(steam_says_valid):
    assert verify(openid_params()) == VICTIM
    # Same site behind a proxy that reports http
    assert verify(openid_params(**{"openid.return_to": RETURN_TO.replace("https", "http")})) == VICTIM


@pytest.mark.parametrize("changes", [
    {"openid.return_to": "https://evil.example/auth/steam/callback"},
    {"openid.signed": "signed,op_endpoint,return_to,response_nonce"},
    {"openid.claimed_id": f"https://evil.example/?https://steamcommunity.com/openid/id/{VICTIM}"},
    {"openid.identity": "https://steamcommunity.com/openid/id/76561198000000002"},
    {"openid.op_endpoint": "https://evil.example/openid/login"},
])
def test_forged_or_replayed_steam_response_is_rejected(steam_says_valid, changes):
    assert verify(openid_params(**changes)) is None


def test_published_jwt_secrets_are_replaced(monkeypatch):
    monkeypatch.setenv("JWT_SECRET_KEY", "change-me-to-a-real-secret")
    get_settings.cache_clear()
    try:
        assert len(get_settings().JWT_SECRET_KEY) == 64
    finally:
        get_settings.cache_clear()


def test_steam_checks_the_backend_and_returns_to_the_website(client, monkeypatch):
    async def verified(params, return_to):
        return VICTIM

    async def summary(steam_id):
        return {}

    monkeypatch.setattr(auth, "verify_steam_openid", verified)
    monkeypatch.setattr(auth, "get_player_summary", summary)
    monkeypatch.setattr(auth.settings, "BACKEND_URL", "https://api.example.com")
    monkeypatch.setattr(auth.settings, "FRONTEND_URL", "https://site.example.com/")

    login = client.get("/auth/steam/login").json()["url"]
    assert "openid.realm=https%3A%2F%2Fapi.example.com&" in login

    callback = client.get("/auth/steam/callback", follow_redirects=False)
    assert callback.headers["location"].startswith("https://site.example.com/#token=")


def test_banner_redirects_for_catalog_games_only(monkeypatch):
    import pandas as pd
    from fastapi import FastAPI

    from backend.api.routes import games

    app = FastAPI()
    app.include_router(games.router, prefix="/games")

    class Catalog:
        _games_df = pd.DataFrame({"app_id": [10]})

    app.state.get_recommender = lambda: Catalog()
    monkeypatch.setitem(games._banners, 10, "https://example.com/shot.jpg")
    web = TestClient(app)

    found = web.get("/games/10/banner", follow_redirects=False)
    assert found.headers["location"] == "https://example.com/shot.jpg"
    assert web.get("/games/11/banner", follow_redirects=False).status_code == 404


def test_top_today_skips_thinly_reviewed_games(monkeypatch):
    import pandas as pd
    from fastapi import FastAPI

    from backend.api.routes import games

    app = FastAPI()
    app.include_router(games.router, prefix="/games")

    class Catalog:
        _games_df = pd.DataFrame({
            "app_id": [1, 2, 3],
            "title": ["Few", "Loved", "Huge"],
            "positive_ratio": [100.0, 97.0, 85.0],
            "user_reviews": [20, 900000, 50000],
            "tags": [["A"], ["B"], ["C"]],
        })

    app.state.get_recommender = lambda: Catalog()

    async def chart():
        return [1, 3, 2]

    monkeypatch.setattr(games, "_most_played_today", chart)
    body = TestClient(app).get("/games/top-today").json()
    assert body["source"] == "today"
    assert [g["title"] for g in body["results"]] == ["Huge", "Loved"]


def test_favourites_seed_recommendations_and_saved_games_are_left_out(client):
    seen = {}

    class Recorder:
        _games_df = None

        def recommend(self, context, n=20, offset=0):
            seen["owned"] = dict(context.owned_games)
            seen["excluded"] = context.excluded_app_ids
            return []

    client.app.dependency_overrides[get_recommender] = lambda: Recorder()
    token = client.post("/auth/steam/connect_id", json={"steam_id": "demo"}).json()["access_token"]
    auth_header = {"Authorization": f"Bearer {token}"}
    for app_id, kind in [(1, "like"), (2, "play_later"), (3, "not_interested")]:
        assert client.post("/feedback", json={"app_id": app_id, "feedback_type": kind}, headers=auth_header).status_code == 200

    assert client.post("/recommendations", headers=auth_header).status_code == 200
    assert seen["owned"][1] == 30.0
    assert seen["excluded"] == {2, 3}


def test_sign_in_returns_to_the_site_when_frontend_url_is_missing(monkeypatch):
    monkeypatch.setattr(auth.settings, "FRONTEND_URL", None)
    monkeypatch.setattr(auth.settings, "STEAM_REALM", "https://api.onrender.com")
    assert auth._frontend_url() == auth.LIVE_SITE
    monkeypatch.setattr(auth.settings, "STEAM_REALM", "http://localhost:3000/")
    assert auth._frontend_url() == "http://localhost:3000"


def test_player_table_finds_games_liked_together(tmp_path):
    from scipy import sparse

    from ml.neighbors import Neighbors, build_table, save_table

    # Five people like games 0 and 1; five others like game 2
    liked = sparse.csr_matrix([[1, 1, 0]] * 5 + [[0, 0, 1]] * 5)
    save_table(np.array([10, 20, 30]), *build_table(liked, top_k=2), path=tmp_path / "n.npz")
    table = Neighbors(tmp_path / "n.npz")

    assert list(table.scores_for([(10, 5.0)])) == [20]
    assert table.strongest_source(20, [(30, 100.0), (10, 1.0)]) == 10
    assert table.scores_for([(999, 5.0)]) == {}


def test_server_runs_the_measured_weights(monkeypatch):
    from backend.config import Settings
    from ml.config import HYBRID

    for name in ("CF_WEIGHT", "CB_WEIGHT", "POP_WEIGHT"):
        monkeypatch.delenv(name, raising=False)
    s = Settings(_env_file=None)
    assert (s.CF_WEIGHT, s.CB_WEIGHT, s.POP_WEIGHT) == (HYBRID.cf_weight, HYBRID.cb_weight, HYBRID.pop_weight)


def test_health_answers_uptime_monitors():
    web = TestClient(app)
    assert web.head("/health").status_code == 200
    assert web.get("/health").json()["status"] == "ok"


def test_covers_outside_the_catalog_come_from_steam_within_a_limit(monkeypatch):
    import pandas as pd
    from fastapi import FastAPI

    from backend.api.routes import games

    web_app = FastAPI()
    web_app.include_router(games.router, prefix="/games")

    class Catalog:
        _games_df = pd.DataFrame({"app_id": [10], "header_image": ["https://example.com/10.jpg"]})

    web_app.state.get_recommender = lambda: Catalog()
    monkeypatch.setitem(games._covers, 11, "https://example.com/11.jpg")
    monkeypatch.setattr(games, "_cover_lookups", [])
    monkeypatch.setattr(games, "COVER_LOOKUPS_PER_5_MIN", 0)
    web = TestClient(web_app)

    for app_id in (10, 11):
        found = web.get(f"/games/{app_id}/header", follow_redirects=False)
        assert found.headers["location"] == f"https://example.com/{app_id}.jpg"
    # Over the limit, so Steam is not asked
    assert web.get("/games/12/header", follow_redirects=False).status_code == 404
