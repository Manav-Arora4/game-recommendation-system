"""
Unit & Integration Tests — FastAPI Backend API
================================================
Tests all API endpoints using FastAPI TestClient with an in-memory SQLite database.
"""

import sys
from pathlib import Path
import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from backend.main import app
from backend.config import get_settings

settings = get_settings()
client = TestClient(app)


# ─── Health Check Test ────────────────────────────────────────────────────────

def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "version" in data


# ─── Auth Endpoint Tests ──────────────────────────────────────────────────────

def test_steam_login_url():
    response = client.get("/auth/steam/login")
    assert response.status_code == 200
    data = response.json()
    assert "url" in data
    assert "steamcommunity.com/openid/login" in data["url"]


def test_logout_endpoint():
    response = client.post("/auth/logout")
    assert response.status_code == 200
    assert "message" in response.json()


# ─── System Stats Endpoint Test ──────────────────────────────────────────────

def test_stats_endpoint():
    response = client.get("/stats")
    assert response.status_code == 200
    data = response.json()
    assert "total_games_in_catalog" in data
    assert "unique_tags" in data
    assert data["unique_tags"] == 441
    assert "models_loaded" in data


# ─── Games Endpoint Tests ─────────────────────────────────────────────────────

def test_games_tags_endpoint():
    response = client.get("/games/tags")
    # Will return 200 if models are loaded or 503 if not
    assert response.status_code in [200, 503]
    if response.status_code == 200:
        data = response.json()
        assert "tags" in data
        assert isinstance(data["tags"], list)


def test_games_search_endpoint():
    response = client.get("/games/search?q=Prince")
    assert response.status_code in [200, 503]
    if response.status_code == 200:
        data = response.json()
        assert "results" in data
        assert "total" in data
        assert "page" in data


def test_games_detail_404():
    response = client.get("/games/999999999")
    assert response.status_code in [404, 503]


# ─── Protected Routes Test (Unauthenticated) ─────────────────────────────────

def test_protected_routes_require_auth():
    response = client.get("/user")
    # Without Authorization header, should return 401
    assert response.status_code == 401

    response = client.post("/recommendations")
    assert response.status_code == 401

    response = client.post("/sync")
    assert response.status_code == 401
