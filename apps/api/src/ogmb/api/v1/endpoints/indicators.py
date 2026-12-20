from __future__ import annotations

import uuid
from collections import defaultdict

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ogmb.application.use_cases.diagnose_missingness import _pick_best_observation
from ogmb.core.database import get_db
from ogmb.infrastructure.db.models.municipality import Municipality
from ogmb.infrastructure.db.models.observation import IndicatorObservation
from ogmb.infrastructure.db.models.ods import Indicator, OdsGoal, ThematicAxis

router = APIRouter(prefix="/indicators", tags=["Indicators"])


@router.get("")
async def list_indicators(
    eixo: str | None = Query(default=None),
    ods_numero: int | None = Query(default=None, ge=1, le=18),
    is_piloto: bool | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
) -> dict[str, object]:
    stmt = (
        select(Indicator, OdsGoal, ThematicAxis)
        .join(OdsGoal, Indicator.ods_id == OdsGoal.id)
        .join(ThematicAxis, Indicator.eixo_id == ThematicAxis.id)
    )
    if eixo:
        stmt = stmt.where(ThematicAxis.slug == eixo)
    if ods_numero is not None:
        stmt = stmt.where(OdsGoal.numero == ods_numero)
    if is_piloto is not None:
        stmt = stmt.where(Indicator.is_piloto == is_piloto)

    rows = (await db.execute(stmt.order_by(Indicator.codigo_indicador))).all()
    items = [
        {
            "id": str(ind.id),
            "codigo_indicador": ind.codigo_indicador,
            "nome": ind.nome,
            "descricao": ind.descricao,
            "eixo_slug": axis.slug,
            "eixo_nome": axis.nome,
            "ods_numero": goal.numero,
            "ods_titulo": goal.titulo,
            "ods_cor_hex": goal.cor_hex,
            "fonte_oficial_primaria": ind.fonte_oficial_primaria,
            "documento_alvo_rag": ind.documento_alvo_rag,
            "unidade": ind.unidade,
            "polaridade": ind.polaridade,
            "obrigatoriedade": ind.obrigatoriedade,
            "regra_verificacao_a4": ind.regra_verificacao_a4,
            "versao": ind.versao,
            "is_piloto": ind.is_piloto,
        }
        for ind, goal, axis in rows
    ]
    return {"total": len(items), "items": items}


@router.get("/{indicator_ref}/completeness-map")
async def get_indicator_completeness_map(
    indicator_ref: str,
    ano: int = Query(default=2024, ge=2015, le=2030),
    db: AsyncSession = Depends(get_db),
) -> dict[str, object]:
    indicator = None
    try:
        ind_uuid = uuid.UUID(indicator_ref)
        indicator = (
            await db.execute(select(Indicator).where(Indicator.id == ind_uuid))
        ).scalar_one_or_none()
    except ValueError:
        indicator = (
            await db.execute(select(Indicator).where(Indicator.codigo_indicador == indicator_ref))
        ).scalar_one_or_none()

    if indicator is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Indicador {indicator_ref} não encontrado.",
        )

    municipalities = (await db.execute(select(Municipality))).scalars().all()
    obs_rows = (
        (
            await db.execute(
                select(IndicatorObservation).where(
                    IndicatorObservation.indicator_id == indicator.id,
                    IndicatorObservation.ano == ano,
                )
            )
        )
        .scalars()
        .all()
    )
    grouped: dict[uuid.UUID, list[IndicatorObservation]] = defaultdict(list)
    for o in obs_rows:
        grouped[o.municipio_id].append(o)

    features = []
    for mun in municipalities:
        if not mun.geom_geojson:
            continue
        best = _pick_best_observation(grouped.get(mun.id, []))
        features.append(
            {
                "type": "Feature",
                "geometry": mun.geom_geojson,
                "properties": {
                    "codigo_ibge": mun.codigo_ibge,
                    "nome": mun.nome,
                    "porte_estrato": mun.porte_estrato,
                    "origem": best.origem if best else "SEM_DADO",
                    "valor": (
                        float(best.valor_numerico)
                        if best and best.valor_numerico is not None
                        else None
                    ),
                    "prob_calibrada": (
                        float(best.prob_calibrada)
                        if best and best.prob_calibrada is not None
                        else None
                    ),
                    "status_publicacao": best.status_publicacao if best else "PUBLICADO",
                },
            }
        )

    return {
        "type": "FeatureCollection",
        "indicator": {
            "id": str(indicator.id),
            "codigo_indicador": indicator.codigo_indicador,
            "nome": indicator.nome,
            "unidade": indicator.unidade,
        },
        "ano": ano,
        "features": features,
    }
