from __future__ import annotations

import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func, select

from ogmb.api.v1.router import api_router
from ogmb.core.config import settings
from ogmb.core.database import AsyncSessionLocal, Base, engine
from ogmb.core.logging import configure_logging
from ogmb.infrastructure.db import models  # noqa: F401
from ogmb.infrastructure.db.models.municipality import Municipality
from ogmb.infrastructure.seeds.run_seeds import run_all_seeds

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncGenerator[None, None]:
    configure_logging()
    if settings.AUTO_CREATE_TABLES:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        async with AsyncSessionLocal() as session:
            count = int(
                (await session.execute(select(func.count()).select_from(Municipality))).scalar_one()
            )
        if count == 0:
            logger.info(
                "Base vazia detectada — executando seeds iniciais (144 municípios + 18 ODS)..."
            )
            await run_all_seeds()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix=settings.API_PREFIX)


@app.get("/", tags=["Root"])
async def root() -> dict[str, str]:
    return {
        "app": "OGMB Core Engine",
        "status": "active",
        "version": settings.APP_VERSION,
    }
