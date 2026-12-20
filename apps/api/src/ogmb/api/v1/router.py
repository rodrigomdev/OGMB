from __future__ import annotations

from fastapi import APIRouter

from ogmb.api.v1.endpoints import health, indicators, municipalities, ods, stats

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(municipalities.router)
api_router.include_router(ods.router)
api_router.include_router(indicators.router)
api_router.include_router(stats.router)
