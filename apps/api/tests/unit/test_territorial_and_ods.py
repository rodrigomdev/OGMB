from __future__ import annotations

from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ogmb.domain.entities.municipality import classify_porte_estrato, normalize_text
from ogmb.infrastructure.db.models.municipality import Municipality
from ogmb.infrastructure.db.models.ods import Indicator, OdsGoal, ThematicAxis
from ogmb.infrastructure.seeds.seed_para_and_ods import (
    seed_para_municipalities,
    seed_thematic_axes_and_ods,
)


def test_classify_porte_estrato() -> None:
    assert classify_porte_estrato(19_999) == "pequeno"
    assert classify_porte_estrato(20_000) == "pequeno"
    assert classify_porte_estrato(20_001) == "medio"
    assert classify_porte_estrato(100_000) == "medio"
    assert classify_porte_estrato(100_001) == "grande"


def test_normalize_text() -> None:
    assert normalize_text("Santarém") == "santarem"
    assert normalize_text("Afuá") == "afua"
    assert normalize_text("São Félix do Xingu") == "sao felix do xingu"


async def test_seed_idempotent_144_municipalities_and_18_ods(db_session: AsyncSession) -> None:
    await seed_thematic_axes_and_ods(db_session)
    await seed_para_municipalities(db_session)
    # Executa uma segunda vez para garantir idempotência
    await seed_thematic_axes_and_ods(db_session)
    await seed_para_municipalities(db_session)

    mun_count = int(
        (await db_session.execute(select(func.count()).select_from(Municipality))).scalar_one()
    )
    axis_count = int(
        (await db_session.execute(select(func.count()).select_from(ThematicAxis))).scalar_one()
    )
    ods_count = int(
        (await db_session.execute(select(func.count()).select_from(OdsGoal))).scalar_one()
    )
    ind_count = int(
        (await db_session.execute(select(func.count()).select_from(Indicator))).scalar_one()
    )

    assert mun_count == 144
    assert axis_count == 4
    assert ods_count == 18
    assert ind_count == 8

    ods18 = (await db_session.execute(select(OdsGoal).where(OdsGoal.numero == 18))).scalar_one()
    assert ods18.is_nacional is True
    assert "Étnico-Racial" in ods18.titulo


async def test_municipalities_search_and_filters(api_client: AsyncClient) -> None:
    res_all = await api_client.get("/api/v1/municipalities?limit=144")
    assert res_all.status_code == 200
    assert res_all.json()["total"] == 144
    assert len(res_all.json()["items"]) == 144

    # Busca sem acento deve encontrar Santarém
    res_search = await api_client.get("/api/v1/municipalities?q=santarem")
    assert res_search.status_code == 200
    names = [item["nome"] for item in res_search.json()["items"]]
    assert "Santarém" in names

    # Filtro por porte
    res_peq = await api_client.get("/api/v1/municipalities?porte=pequeno")
    assert res_peq.status_code == 200
    assert res_peq.json()["total"] > 0
    assert all(item["porte_estrato"] == "pequeno" for item in res_peq.json()["items"])


async def test_municipalities_geojson_feature_collection(api_client: AsyncClient) -> None:
    res = await api_client.get("/api/v1/municipalities/geojson")
    assert res.status_code == 200
    body = res.json()
    assert body["type"] == "FeatureCollection"
    assert len(body["features"]) == 144
    first = body["features"][0]
    assert first["type"] == "Feature"
    assert first["geometry"] is not None
    assert "codigo_ibge" in first["properties"]


async def test_ods_and_indicators_endpoints(api_client: AsyncClient) -> None:
    res_ods = await api_client.get("/api/v1/ods")
    assert res_ods.status_code == 200
    ods_body = res_ods.json()
    assert ods_body["total_eixos"] == 4
    assert ods_body["total_ods"] == 18
    assert ods_body["total_indicadores"] == 8

    res_ind = await api_client.get("/api/v1/indicators?is_piloto=true")
    assert res_ind.status_code == 200
    assert res_ind.json()["total"] == 8
