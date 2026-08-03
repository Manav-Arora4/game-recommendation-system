"""
Database Setup
===============
Async SQLAlchemy engine supporting PostgreSQL (Neon/Render) and SQLite fallback.
"""

import re
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from backend.config import get_settings

settings = get_settings()

db_url = settings.DATABASE_URL or "sqlite+aiosqlite:///./steam_recommender.db"

# Normalize any postgres:// or postgresql:// prefix to postgresql+asyncpg://
# Also works if already postgresql+asyncpg://
if db_url.startswith("postgres://"):
    db_url = "postgresql+asyncpg://" + db_url[len("postgres://"):]
elif db_url.startswith("postgresql://"):
    db_url = "postgresql+asyncpg://" + db_url[len("postgresql://"):]

# Strip sslmode=... query param — asyncpg uses ssl= connect_args instead
db_url = re.sub(r"[?&]sslmode=[^&]*", "", db_url)
# Clean up trailing ? if sslmode was the only param
db_url = db_url.rstrip("?&")

# asyncpg requires ssl=True for Neon/Render Postgres — pass via connect_args
connect_args = {}
is_postgres = db_url.startswith("postgresql+asyncpg://")
if is_postgres:
    connect_args["ssl"] = "require"

engine = create_async_engine(
    db_url,
    echo=settings.DEBUG,
    connect_args=connect_args,
)

AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy models."""
    pass


async def init_db():
    """Create all database tables on startup and add missing columns."""
    import backend.models.models  # Ensures all SQLAlchemy models are registered with Base.metadata

    # 1. Create all tables in a clean, primary transaction block
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # 2. Optional: pg_trgm extension (isolated so failure won't abort table creation)
    try:
        async with engine.begin() as conn:
            from sqlalchemy import text
            await conn.execute(text("CREATE EXTENSION IF NOT EXISTS pg_trgm;"))
    except Exception:
        pass

    # 3. Optional: schema migration for game_name column (isolated)
    try:
        async with engine.begin() as conn:
            from sqlalchemy import text
            await conn.execute(text("ALTER TABLE steam_library ADD COLUMN game_name VARCHAR(500);"))
    except Exception:
        pass  # Column already exists


async def get_db():
    """FastAPI dependency: yields a DB session and closes it after the request."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
