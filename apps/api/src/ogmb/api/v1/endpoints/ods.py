from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ogmb.core.database import get_db
from ogmb.infrastructure.db.models.ods import Indicator, OdsGoal, ThematicAxis

router = APIRouter(prefix="/ods", tags=["ODS Catalog"])


@router.get("")
async def list_ods_hierarchy(db: AsyncSession = Depends(get_db)) -> dict[str, object]:
    axes = (await db.execute(select(ThematicAxis).order_by(ThematicAxis.id))).scalars().all()
    ods_goals = (await db.execute(select(OdsGoal).order_by(OdsGoal.numero))).scalars().all()
    indicators = (
        (await db.execute(select(Indicator).order_by(Indicator.codigo_indicador))).scalars().all()
    )

    inds_by_ods: dict[int, list[dict[str, object]]] = {}
    for ind in indicators:
        inds_by_ods.setdefault(ind.ods_id, []).append(
            {
                "id": str(ind.id),
                "codigo_indicador": ind.codigo_indicador,
                "nome": ind.nome,
                "unidade": ind.unidade,
                "polaridade": ind.polaridade,
                "fonte_oficial_primaria": ind.fonte_oficial_primaria,
                "is_piloto": ind.is_piloto,
            }
        )

    ods_by_axis: dict[int, list[dict[str, object]]] = {}
    for goal in ods_goals:
        ods_inds = inds_by_ods.get(goal.id, [])
        ods_by_axis.setdefault(goal.eixo_id, []).append(
            {
                "id": goal.id,
                "numero": goal.numero,
                "titulo": goal.titulo,
                "descricao": goal.descricao,
                "cor_hex": goal.cor_hex,
                "is_nacional": goal.is_nacional,
                "total_indicadores": len(ods_inds),
                "indicadores": ods_inds,
            }
        )

    return {
        "total_eixos": len(axes),
        "total_ods": len(ods_goals),
        "total_indicadores": len(indicators),
        "eixos": [
            {
                "id": ax.id,
                "slug": ax.slug,
                "nome": ax.nome,
                "descricao": ax.descricao,
                "cor_hex": ax.cor_hex,
                "fundamento_legal": ax.fundamento_legal,
                "impacto_fiscal": ax.impacto_fiscal,
                "ods": ods_by_axis.get(ax.id, []),
            }
            for ax in axes
        ],
    }
