from __future__ import annotations

from collections.abc import AsyncGenerator

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from ogmb.core.config import settings
from ogmb.core.database import Base, get_db
from ogmb.infrastructure.db import models  # noqa: F401
from ogmb.infrastructure.seeds.seed_observations import seed_pilot_observations
from ogmb.infrastructure.seeds.seed_para_and_ods import (
    seed_para_municipalities,
    seed_thematic_axes_and_ods,
)
from ogmb.main import app


@pytest.fixture
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", future=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
    async with session_factory() as session:
        yield session

    await engine.dispose()


@pytest.fixture
async def seeded_session(db_session: AsyncSession) -> AsyncSession:
    await seed_thematic_axes_and_ods(db_session)
    await seed_para_municipalities(db_session)
    await seed_pilot_observations(db_session)
    return db_session


@pytest.fixture
async def api_client(seeded_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    settings.AUTO_CREATE_TABLES = False

    async def _override_get_db() -> AsyncGenerator[AsyncSession, None]:
        yield seeded_session

    app.dependency_overrides[get_db] = _override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client
    app.dependency_overrides.clear()
