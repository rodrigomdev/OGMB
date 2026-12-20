from __future__ import annotations

import httpx
import respx
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ogmb.infrastructure.connectors import InepConnector, TseConnector
from ogmb.infrastructure.db.models.observation import IndicatorObservation, IngestionAuditLog


@respx.mock
async def test_connector_retries_on_429_and_persists_audit_log(
    seeded_session: AsyncSession,
) -> None:
    connector = InepConnector()
    url = connector.build_endpoint_url(2024)

    route = respx.get(url).mock(
        side_effect=[
            httpx.Response(429, json={"detail": "rate limited"}),
            httpx.Response(
                200,
                json={
                    "items": [
                        {"codigo_ibge": "1501402", "codigo_indicador": "IND_04", "valor": 5.4},
                        {
                            "codigo_ibge": "1500305",
                            "codigo_indicador": "IND_04",
                            "valor": None,
                            "motivo": "AUSENTE_NAO_DIVULGADO",
                        },
                    ]
                },
            ),
        ]
    )

    audit = await connector.ingest(seeded_session, ano=2024)
    assert route.call_count == 2
    assert audit.status == "SUCESSO"
    assert audit.http_status == 200
    assert audit.payload_md5 is not None
    assert len(audit.payload_md5) == 32
    assert audit.registros_processados == 2
    assert audit.registros_ausentes == 1

    logs = (await seeded_session.execute(select(IngestionAuditLog))).scalars().all()
    assert len(logs) == 1


@respx.mock
async def test_tse_connector_upsert_idempotency(seeded_session: AsyncSession) -> None:
    connector = TseConnector()
    url = connector.build_endpoint_url(2024)
    respx.get(url).mock(
        return_value=httpx.Response(
            200,
            json={
                "items": [
                    {"codigo_ibge": "1501402", "vagas_mulheres": 7, "vagas_totais": 35},
                ]
            },
        )
    )

    await connector.ingest(seeded_session, ano=2024)
    await connector.ingest(seeded_session, ano=2024)

    obs_rows = (
        (
            await seeded_session.execute(
                select(IndicatorObservation).where(
                    IndicatorObservation.ano == 2024,
                    IndicatorObservation.origem == "OFICIAL",
                    IndicatorObservation.fonte_detalhe == "TSE (Repositório de Dados Eleitorais)",
                )
            )
        )
        .scalars()
        .all()
    )
    assert len(obs_rows) == 1
    assert float(obs_rows[0].valor_numerico) == 20.0


async def test_gaps_dashboard_completeness_map_and_overview(api_client: AsyncClient) -> None:
    res_gaps = await api_client.get("/api/v1/municipalities/1501402/gaps")
    assert res_gaps.status_code == 200
    gaps_body = res_gaps.json()
    assert gaps_body["municipio"]["nome"] == "Belém"
    assert len(gaps_body["matriz"]) == 8
    assert len(gaps_body["anos"]) == 6

    res_dash = await api_client.get("/api/v1/municipalities/1501402/dashboard?ano=2024")
    assert res_dash.status_code == 200
    dash = res_dash.json()
    assert dash["municipio"]["codigo_ibge"] == "1501402"
    assert len(dash["eixos"]) == 4
    grandezas = dash["grandezas"]
    assert grandezas["total_indicadores_catalogo"] == 8
    assert (
        grandezas["oficiais_coletados"]
        + grandezas["rag_recuperados"]
        + grandezas["estimados_cientificamente"]
        + grandezas["abstencoes_declaradas"]
        == 8
    )

    res_map = await api_client.get("/api/v1/indicators/IND_08/completeness-map?ano=2024")
    assert res_map.status_code == 200
    map_body = res_map.json()
    assert map_body["type"] == "FeatureCollection"
    assert len(map_body["features"]) == 144

    res_overview = await api_client.get("/api/v1/stats/overview?ano=2024")
    assert res_overview.status_code == 200
    ov = res_overview.json()
    assert ov["total_municipios"] == 144
    assert ov["total_ods"] == 18
    assert len(ov["por_porte"]) == 3
