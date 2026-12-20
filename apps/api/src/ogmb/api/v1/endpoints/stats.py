from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from ogmb.application.use_cases.diagnose_missingness import build_overview_stats
from ogmb.core.database import get_db

router = APIRouter(prefix="/stats", tags=["Statistics"])


@router.get("/overview")
async def get_overview_stats(
    ano: int = Query(default=2024, ge=2015, le=2030),
    db: AsyncSession = Depends(get_db),
) -> dict[str, object]:
    return await build_overview_stats(db, ano=ano)
