"""
PostgreSQL async session factory for VaaniRx GxP entities.
Uses SQLAlchemy 2.x async engine with asyncpg driver.
"""

import os
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase

DATABASE_URL = os.getenv(
    "GXP_DATABASE_URL",
    "postgresql+asyncpg://vaanirx:vaanirx@localhost:5432/vaanirx_gxp"
)

engine = create_async_engine(
    DATABASE_URL,
    pool_size=10,
    max_overflow=20,
    pool_pre_ping=True,
    echo=False,
)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
    autocommit=False,
)


class Base(DeclarativeBase):
    pass


async def get_db_session() -> AsyncSession:
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def create_all_tables():
    """Call once at startup to create tables if they don't exist."""
    async with engine.begin() as conn:
        from . import gxp_models  # noqa — ensures models are registered before create_all
        await conn.run_sync(Base.metadata.create_all)
