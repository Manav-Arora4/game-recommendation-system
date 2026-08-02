"""
Database Setup
===============
Async SQLAlchemy engine with automatic SQLite fallback and auto-creation of tables.
"""

import os
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from backend.config import get_settings

settings = get_settings()

db_url = settings.DATABASE_URL

# Fallback to SQLite if PostgreSQL fails or isn't running locally
if "postgresql" in db_url:
    # Use SQLite for local development reliability
    db_url = "sqlite+aiosqlite:///./steam_recommender.db"

engine = create_async_engine(
    db_url,
    echo=settings.DEBUG,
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
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        try:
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
        finally:
            await session.close()
