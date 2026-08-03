"""
FastAPI Application
====================
Loads the HybridRecommender once at startup (lifespan context).
All routes get the recommender via dependency injection.
"""

import logging
import sys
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
    """Return the loaded HybridRecommender. Raises if not loaded."""
    if _recommender is None:
        raise RuntimeError("Recommender not loaded. Is the server starting up?")
    return _recommender


# ─── Lifespan ─────────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Load ML models once on startup, release on shutdown.
    Using lifespan instead of deprecated @app.on_event for FastAPI 0.95+.
    """
    global _recommender

    from backend.database import init_db
    try:
        await init_db()
    except Exception as e:
        log.warning(f"Database init warning: {e}")

    from pathlib import Path
    from ml.config import LIGHTFM_MODEL_PATH, FAISS_INDEX_PATH, GAME_EMBEDDINGS_PATH

    models_exist = all([
        LIGHTFM_MODEL_PATH.exists(),
        FAISS_INDEX_PATH.exists(),
        GAME_EMBEDDINGS_PATH.exists(),
    ])

    if models_exist:
        log.info("Loading HybridRecommender ...")
        from ml.predict import HybridRecommender
        _recommender = HybridRecommender(
            cf_weight=settings.CF_WEIGHT,
            cb_weight=settings.CB_WEIGHT,
            pop_weight=settings.POP_WEIGHT,
        )
        _recommender.load()
        log.info("HybridRecommender ready.")
    else:
        log.warning(
            "Model artifacts not found. Run 'python ml/train_hybrid.py' first. "
            "Recommendation endpoints will return 503 until models are loaded."
        )

    yield

    # Cleanup
    _recommender = None
    log.info("HybridRecommender unloaded.")


# ─── App Factory ──────────────────────────────────────────────────────────────

def create_app() -> FastAPI:
    app = FastAPI(
        title="Recommendation btw API",
        description="""
Recommendation btw — AI-powered Steam game recommendation platform.
        """,
        version="1.0.0",
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    # CORS — allow frontend
    origins = settings.cors_origins_list
    allow_creds = True
    if "*" in origins:
        allow_creds = False

    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=allow_creds,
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
    @app.get("/health", include_in_schema=False)
    async def health():
        return {"status": "ok", "version": "1.0.0"}

    return app


app = create_app()
