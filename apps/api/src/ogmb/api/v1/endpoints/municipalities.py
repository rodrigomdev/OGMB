from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from ogmb.application.use_cases.diagnose_missingness import (
    build_municipality_dashboard,
    build_municipality_gaps,
    compute_municipality_completeness_map,
)
from ogmb.core.database import get_db
from ogmb.domain.entities.municipality import normalize_text
from ogmb.infrastructure.db.models.municipality import Municipality

router = APIRouter(prefix="/municipalities", tags=["Municipalities"])


def _serialize_municipality(
    mun: Municipality, comp: dict[str, object] | None = None
) -> dict[str, object]:
    payload: dict[str, object] = {
        "id": str(mun.id),
        "codigo_ibge": mun.codigo_ibge,
        "nome": mun.nome,
        "uf": mun.uf,
        "microrregiao": mun.microrregiao,
        "mesorregiao": mun.mesorregiao,
        "regiao_integracao": mun.regiao_integracao,
        "populacao": mun.populacao,
        "porte_estrato": mun.porte_estrato,
        "area_km2": float(mun.area_km2) if mun.area_km2 is not None else None,
        "densidade_demografica": (
            float(mun.densidade_demografica) if mun.densidade_demografica is not None else None
        ),
        "idhm": float(mun.idhm) if mun.idhm is not None else None,
        "pib_per_capita": float(mun.pib_per_capita) if mun.pib_per_capita is not None else None,
        "transferencias_per_capita": (
            float(mun.transferencias_per_capita)
            if mun.transferencias_per_capita is not None
            else None
        ),
        "pct_receitas_proprias": (
            float(mun.pct_receitas_proprias) if mun.pct_receitas_proprias is not None else None
        ),
    }
    if comp is not None:
        payload["completude"] = comp
    return payload


@router.get("")
async def list_municipalities(
    q: str | None = Query(default=None, description="Busca por nome (sem acento) ou código IBGE"),
    porte: str | None = Query(default=None, pattern="^(pequeno|medio|grande)$"),
    regiao_integracao: str | None = Query(default=None),
    ano: int = Query(default=2024, ge=2015, le=2030),
    limit: int = Query(default=50, ge=1, le=144),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
) -> dict[str, object]:
    stmt = select(Municipality)
    count_stmt = select(func.count()).select_from(Municipality)

    filters = []
    if q:
        q_norm = normalize_text(q)
        filters.append(
            or_(
                Municipality.nome_normalizado.contains(q_norm),
                Municipality.codigo_ibge.contains(q.strip()),
            )
        )
    if porte:
        filters.append(Municipality.porte_estrato == porte)
    if regiao_integracao:
        filters.append(Municipality.regiao_integracao == regiao_integracao)

    if filters:
        stmt = stmt.where(*filters)
        count_stmt = count_stmt.where(*filters)

    total = int((await db.execute(count_stmt)).scalar_one())
    items = (
        (
            await db.execute(
                stmt.order_by(Municipality.populacao.desc(), Municipality.nome.asc())
                .offset(offset)
                .limit(limit)
            )
        )
        .scalars()
        .all()
    )
    comp_map = await compute_municipality_completeness_map(db, ano=ano)
    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "items": [_serialize_municipality(m, comp_map.get(m.codigo_ibge)) for m in items],
    }


@router.get("/geojson")
async def get_municipalities_geojson(
    ano: int = Query(default=2024, ge=2015, le=2030),
    db: AsyncSession = Depends(get_db),
) -> dict[str, object]:
    municipalities = (
        (await db.execute(select(Municipality).order_by(Municipality.nome.asc()))).scalars().all()
    )
    comp_map = await compute_municipality_completeness_map(db, ano=ano)
    features = []
    for mun in municipalities:
        if not mun.geom_geojson:
            continue
        comp = comp_map.get(mun.codigo_ibge, {})
        features.append(
            {
                "type": "Feature",
                "geometry": mun.geom_geojson,
                "properties": {
                    "codigo_ibge": mun.codigo_ibge,
                    "nome": mun.nome,
                    "porte_estrato": mun.porte_estrato,
                    "regiao_integracao": mun.regiao_integracao,
                    "populacao": mun.populacao,
                    "idhm": float(mun.idhm) if mun.idhm is not None else None,
                    "completude_pct": comp.get("completude_pct", 0.0),
                    "completude_oficial_pct": comp.get("completude_oficial_pct", 0.0),
                    "fonte_predominante": comp.get("fonte_predominante", "SEM_DADO"),
                    "nivel": comp.get("nivel", "em_recuperacao"),
                },
            }
        )
    return {"type": "FeatureCollection", "features": features}


@router.get("/{codigo_ibge}")
async def get_municipality_detail(
    codigo_ibge: str,
    ano: int = Query(default=2024, ge=2015, le=2030),
    db: AsyncSession = Depends(get_db),
) -> dict[str, object]:
    mun = (
        await db.execute(select(Municipality).where(Municipality.codigo_ibge == codigo_ibge))
    ).scalar_one_or_none()
    if mun is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Município IBGE {codigo_ibge} não encontrado.",
        )
    comp_map = await compute_municipality_completeness_map(db, ano=ano)
    return _serialize_municipality(mun, comp_map.get(mun.codigo_ibge))


@router.get("/{codigo_ibge}/geometry")
async def get_municipality_geometry(
    codigo_ibge: str,
    db: AsyncSession = Depends(get_db),
) -> dict[str, object]:
    mun = (
        await db.execute(select(Municipality).where(Municipality.codigo_ibge == codigo_ibge))
    ).scalar_one_or_none()
    if mun is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Município IBGE {codigo_ibge} não encontrado.",
        )
    return {
        "type": "Feature",
        "geometry": mun.geom_geojson,
        "properties": {
            "codigo_ibge": mun.codigo_ibge,
            "nome": mun.nome,
            "uf": mun.uf,
        },
    }


@router.get("/{codigo_ibge}/dashboard")
async def get_municipality_dashboard(
    codigo_ibge: str,
    ano: int = Query(default=2024, ge=2015, le=2030),
    db: AsyncSession = Depends(get_db),
) -> dict[str, object]:
    mun = (
        await db.execute(select(Municipality).where(Municipality.codigo_ibge == codigo_ibge))
    ).scalar_one_or_none()
    if mun is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Município IBGE {codigo_ibge} não encontrado.",
        )
    return await build_municipality_dashboard(db, mun, ano=ano)


@router.get("/{codigo_ibge}/gaps")
async def get_municipality_gaps(
    codigo_ibge: str,
    db: AsyncSession = Depends(get_db),
) -> dict[str, object]:
    mun = (
        await db.execute(select(Municipality).where(Municipality.codigo_ibge == codigo_ibge))
    ).scalar_one_or_none()
    if mun is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Município IBGE {codigo_ibge} não encontrado.",
        )
    return await build_municipality_gaps(db, mun)
