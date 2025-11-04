# app/models/db_models.py
from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy import Integer, String, Text, DateTime, JSON, ForeignKey, Index, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy.pool import NullPool
from app.config import settings
import asyncio
import logging

logger = logging.getLogger(__name__)

# --- Engine / Session setup (async) ---
# Use NullPool in many containerized deployments to avoid long-lived connections across forks.
DATABASE_URL = settings.pg_dsn()

# create_async_engine accepts future-style arguments. echo=False in prod.
_engine = create_async_engine(
    DATABASE_URL,
    echo=False,
    poolclass=NullPool,
    future=True,
)

AsyncSessionLocal = async_sessionmaker(
    bind=_engine,
    expire_on_commit=False,
    class_=AsyncSession,
)

# --- Declarative base ---
class Base(DeclarativeBase):
    pass


# --- DB models ---
class Document(Base):
    __tablename__ = "documents"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(512), nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    uploaded_by: Mapped[str | None] = mapped_column(String(256), nullable=True)
    created_at: Mapped = mapped_column(DateTime(timezone=True), server_default=func.now())

    # relationship to chunks
    chunks: Mapped[list["Chunk"]] = relationship("Chunk", back_populates="document", cascade="all, delete-orphan")


class Chunk(Base):
    __tablename__ = "chunks"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    document_id: Mapped[int] = mapped_column(Integer, ForeignKey("documents.id", ondelete="CASCADE"), index=True)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    content_hash: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    embedding_version: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    embedding_meta: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped = mapped_column(DateTime(timezone=True), server_default=func.now())

    document: Mapped["Document"] = relationship("Document", back_populates="chunks")


# Indexes useful for retrieval / dedup
Index("ix_chunks_contenthash_embedver", Chunk.content_hash, Chunk.embedding_version)


# --- Dependency: get async DB session ---
async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    Provide a transactional async DB session for FastAPI endpoints.
    Example usage in path operation:
        async with get_db() as session:
            ...
    """
    async with AsyncSessionLocal() as session:
        yield session


# --- helper to create DB schema (useful for dev; production should use Alembic) ---
async def create_db_tables() -> None:
    """
    Create DB tables using SQLAlchemy metadata. For development only.
    Production: prefer Alembic migrations.
    """
    async with _engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Database tables created (sync with Alembic recommended).")


# --- Health-check utility ---
async def test_connection() -> bool:
    try:
        async with _engine.connect() as conn:
            await conn.execute("SELECT 1")
        return True
    except Exception as exc:
        logger.exception("Database connection test failed: %s", exc)
        return False
