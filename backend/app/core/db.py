from collections.abc import AsyncIterator
from functools import lru_cache
from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlmodel import create_engine
from sqlmodel.ext.asyncio.session import AsyncSession

from app.core.config import settings


@lru_cache
def engine():
    return create_async_engine(
        settings().database_url.get_secret_value(),
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=0,
        pool_timeout=5,
        connect_args={"connect_timeout": 5, "options": "-c statement_timeout=5000"},
    )


@lru_cache
def sync_engine():
    """Separate sync connection for Alembic and interactive bootstrap/seed CLI."""
    return create_engine(settings().database_url.get_secret_value(), pool_pre_ping=True)


async def get_session() -> AsyncIterator[AsyncSession]:
    factory = async_sessionmaker(engine(), class_=AsyncSession, expire_on_commit=False)
    async with factory() as session:
        yield session


SessionDep = Annotated[AsyncSession, Depends(get_session)]
