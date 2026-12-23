"""
FastAPI Application
====================
Loads the HybridRecommender once at startup (lifespan context).
All routes get the recommender via dependency injection.
"""

import asyncio
import logging
import sys
import threading
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

# Ensure project root is in sys.path when running on cloud hosts (Render/Linux)
root_dir = Path(__file__).resolve().parent.parent
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend.config import get_settings
from backend.api.routes import auth, users, games, recommendations, feedback, stats, sync

log = logging.getLogger(__name__)
settings = get_settings()


# ─── ML Recommender Singleton ─────────────────────────────────────────────────
# Stored at module level so all routes can access it via app.state

_recommender = None


def get_recommender():
    """Return the loaded HybridRecommender. Returns None while warming up."""
    return _recommender


# ─── Lifespan ─────────────────────────────────────────────────────────────────

def _load_recommender_background() -> None:
    """Run in a daemon thread so the port binds immediately."""
    global _recommender
    try:
        from ml.predict import HybridRecommender
        rec = HybridRecommender(
            cf_weight=settings.CF_WEIGHT,
            cb_weight=settings.CB_WEIGHT,
            pop_weight=settings.POP_WEIGHT,
        )
        rec.load()  # falls back to games_catalog.parquet if pkl files missing
        _recommender = rec
        log.info("HybridRecommender ready (background load complete).")
    except Exception as e:
        log.error(f"Failed to load HybridRecommender: {e}")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Load ML models once on startup (in background thread), release on shutdown.
    Server binds to port immediately; recommender becomes available ~10-30s later.
    """
    global _recommender

    from backend.database import init_db
    try:
        await init_db()
    except Exception as e:
        log.warning(f"Database init warning: {e}")

    # Launch recommender loading in background thread so port binds immediately
    log.info("Spawning background thread to load HybridRecommender ...")
    t = threading.Thread(target=_load_recommender_background, daemon=True)
    t.start()

    yield

    # Cleanup
    _recommender = None
    log.info("HybridRecommender unloaded.")


# ─── App Factory ──────────────────────────────────────────────────────────────

def create_app() -> FastAPI:
    app = FastAPI(
        title="Recommendation btw API",
        description="""
Recommendation btw — Machine learning Steam game recommendation platform.
        """,
        version="1.0.0",
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    # CORS — allow all origins for Bearer token API
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Attach recommender getter to app state
    app.state.get_recommender = get_recommender

    # Register routes
    app.include_router(auth.router,            prefix="/auth",            tags=["Authentication"])
    app.include_router(users.router,           prefix="/user",            tags=["User"])
    app.include_router(games.router,           prefix="/games",           tags=["Games"])
    app.include_router(recommendations.router, prefix="/recommendations", tags=["Recommendations"])
    app.include_router(feedback.router,        prefix="/feedback",        tags=["Feedback"])
    app.include_router(stats.router,           prefix="/stats",           tags=["Stats"])
    app.include_router(sync.router,            prefix="/sync",            tags=["Sync"])

    # Health check
    # HEAD too: uptime monitors use it
    @app.api_route("/health", methods=["GET", "HEAD"], include_in_schema=False)
    async def health():
        return {"status": "ok", "version": "1.0.0"}

    return app


app = create_app()
