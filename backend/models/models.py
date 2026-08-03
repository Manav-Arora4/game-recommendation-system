"""
SQLAlchemy Database Models
===========================
"""

import uuid
from datetime import datetime
from typing import List, Optional

from sqlalchemy import (
    BigInteger, Boolean, DateTime, Float, ForeignKey,
    Integer, String, Text, JSON, Index, func,
)
from sqlalchemy.dialects.postgresql import UUID, ARRAY
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    steam_id: Mapped[str] = mapped_column(String(20), unique=True, nullable=False, index=True)
    username: Mapped[Optional[str]] = mapped_column(String(255))
    avatar_url: Mapped[Optional[str]] = mapped_column(Text)
    profile_url: Mapped[Optional[str]] = mapped_column(Text)
    country_code: Mapped[Optional[str]] = mapped_column(String(10))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    last_sync_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))

    # Relationships
    library: Mapped[List["SteamLibraryEntry"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    feedback: Mapped[List["UserFeedback"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    cached_recommendations: Mapped[List["CachedRecommendation"]] = relationship(back_populates="user", cascade="all, delete-orphan")


class SteamLibraryEntry(Base):
    __tablename__ = "steam_library"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    app_id: Mapped[int] = mapped_column(Integer, nullable=False)
    game_name: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    playtime_forever: Mapped[float] = mapped_column(Float, default=0)       # minutes
    playtime_2weeks: Mapped[Optional[float]] = mapped_column(Float)          # minutes
    last_played: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    synced_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    # Relationship
    user: Mapped["User"] = relationship(back_populates="library")

    __table_args__ = (
        Index("ix_library_user_app", "user_id", "app_id", unique=True),
    )


class Game(Base):
    __tablename__ = "games"

    app_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(500), nullable=False, index=True)
    date_release: Mapped[Optional[datetime]] = mapped_column(DateTime)
    release_year: Mapped[Optional[int]] = mapped_column(Integer)

    # Platform support
    win: Mapped[bool] = mapped_column(Boolean, default=True)
    mac: Mapped[bool] = mapped_column(Boolean, default=False)
    linux: Mapped[bool] = mapped_column(Boolean, default=False)
    steam_deck: Mapped[bool] = mapped_column(Boolean, default=False)

    # Review / rating data
    rating: Mapped[Optional[str]] = mapped_column(String(100))
    positive_ratio: Mapped[Optional[float]] = mapped_column(Float)
    user_reviews: Mapped[int] = mapped_column(Integer, default=0)

    # Pricing
    price_final: Mapped[Optional[float]] = mapped_column(Float)
    price_original: Mapped[Optional[float]] = mapped_column(Float)
    discount: Mapped[Optional[float]] = mapped_column(Float)

    # Metadata from games_metadata.json
    description: Mapped[Optional[str]] = mapped_column(Text)
    tags: Mapped[Optional[List[str]]] = mapped_column(JSON)

    # Computed scores (filled by ML pipeline)
    popularity_score: Mapped[Optional[float]] = mapped_column(Float)

    # Relationships
    feedback: Mapped[List["UserFeedback"]] = relationship(back_populates="game")

    __table_args__ = (
        Index("ix_games_title_trgm", "title", postgresql_using="gin",
              postgresql_ops={"title": "gin_trgm_ops"}),
    )


class CachedRecommendation(Base):
    __tablename__ = "cached_recommendations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    # JSON array of {app_id, score, cf_score, cb_score, pop_score, explanation}
    recommendations: Mapped[dict] = mapped_column(JSON, nullable=False)
    model_version: Mapped[str] = mapped_column(String(50), default="v1")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))

    user: Mapped["User"] = relationship(back_populates="cached_recommendations")


class UserFeedback(Base):
    __tablename__ = "user_feedback"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    app_id: Mapped[int] = mapped_column(Integer, ForeignKey("games.app_id", ondelete="CASCADE"), nullable=False)
    # Feedback types: "like", "dislike", "own", "not_interested", "play_later"
    feedback_type: Mapped[str] = mapped_column(String(50), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    user: Mapped["User"] = relationship(back_populates="feedback")
    game: Mapped["Game"] = relationship(back_populates="feedback")

    __table_args__ = (
        Index("ix_feedback_user_game", "user_id", "app_id"),
    )
