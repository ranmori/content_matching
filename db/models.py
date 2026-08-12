"""
SQLAlchemy models for the content-matching / QA-scoring pipeline.

DATABASE_URL controls the backend:
  - MySQL (production / Railway / PlanetScale):
      mysql+pymysql://user:password@host:port/dbname
  - SQLite (local dev / tests, no server required):
      sqlite:///local.db

Same code path either way — this is deliberate: local dev and CI run
against SQLite for speed, the deployed version points at real MySQL.
"""
import os
from sqlalchemy import (
    create_engine, Column, Integer, String, Text, Boolean,
    DECIMAL, TIMESTAMP, ForeignKey, func
)
from sqlalchemy.orm import declarative_base, relationship, sessionmaker

DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///local.db")

engine = create_engine(DATABASE_URL, future=True)
SessionLocal = sessionmaker(bind=engine, future=True)
Base = declarative_base()


class ContentItem(Base):
    __tablename__ = "content_items"

    id = Column(Integer, primary_key=True)
    topic = Column(String(64), nullable=False, index=True)
    difficulty = Column(String(16), nullable=False)
    title = Column(String(255), nullable=False)
    body = Column(Text, nullable=False)
    created_at = Column(TIMESTAMP, server_default=func.now())

    matches = relationship("ContentMatch", back_populates="matched_content")


class StudentResponse(Base):
    __tablename__ = "student_responses"

    id = Column(Integer, primary_key=True)
    student_ref = Column(String(32), nullable=False, index=True)
    error_description = Column(Text, nullable=False)
    created_at = Column(TIMESTAMP, server_default=func.now())

    matches = relationship("ContentMatch", back_populates="response")


class ContentMatch(Base):
    __tablename__ = "content_matches"

    id = Column(Integer, primary_key=True, autoincrement=True)
    response_id = Column(Integer, ForeignKey("student_responses.id"), nullable=False)
    matched_content_id = Column(Integer, ForeignKey("content_items.id"), nullable=False)
    confidence_score = Column(DECIMAL(5, 4), nullable=False)
    flagged_for_review = Column(Boolean, nullable=False, default=False)
    created_at = Column(TIMESTAMP, server_default=func.now())

    response = relationship("StudentResponse", back_populates="matches")
    matched_content = relationship("ContentItem", back_populates="matches")


def init_db():
    """Create all tables. Safe to call repeatedly (no-op if they exist)."""
    Base.metadata.create_all(engine)


def get_session():
    return SessionLocal()
