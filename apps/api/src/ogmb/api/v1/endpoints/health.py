from __future__ import annotations

import logging

import httpx
import redis.asyncio as aioredis
from fastapi import APIRouter, Depends, Response, status
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from ogmb.core.config import settings
from ogmb.core.database import get_db

logger = logging.getLogger(__name__)
router = APIRouter()


async def _check_database(db: AsyncSession) -> bool:
    try:
        result = await db.execute(text("SELECT 1"))
        return result.scalar() == 1
    except Exception as exc:  # pragma: no cover - defensive logging
        logger.warning("Database healthcheck failed: %s", exc)
        return False


async def _check_redis() -> bool:
    try:
        client = aioredis.from_url(
            settings.REDIS_URL,
            decode_responses=True,
            socket_connect_timeout=1.5,
            socket_timeout=1.5,
        )
        try:
            pong = await client.ping()
            return bool(pong)
        finally:
            await client.aclose()
    except Exception:
        return False


async def _check_minio() -> bool:
    scheme = "https" if settings.MINIO_SECURE else "http"
    url = f"{scheme}://{settings.MINIO_ENDPOINT}/minio/health/live"
    try:
        async with httpx.AsyncClient(timeout=1.5) as client:
            resp = await client.get(url)
            return resp.status_code == 200
    except Exception:
        return False


@router.get("/health/live", status_code=status.HTTP_200_OK, tags=["Health"])
async def liveness() -> dict[str, str]:
    return {"status": "alive"}


@router.get("/health/ready", tags=["Health"])
async def readiness(
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> dict[str, object]:
    db_ok = await _check_database(db)
    redis_ok = await _check_redis()
    minio_ok = await _check_minio()

    overall = db_ok and redis_ok and minio_ok
    if not overall:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE

    return {
        "database": db_ok,
        "redis": redis_ok,
        "minio": minio_ok,
        "overall": overall,
    }
