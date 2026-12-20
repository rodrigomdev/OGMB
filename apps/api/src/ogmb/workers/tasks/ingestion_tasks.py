from __future__ import annotations

import asyncio
import logging

from ogmb.core.database import AsyncSessionLocal
from ogmb.infrastructure.connectors import (
    DatasusConnector,
    IbgeConnector,
    InepConnector,
    SnisConnector,
    TseConnector,
)
from ogmb.workers.celery_app import celery_app

logger = logging.getLogger(__name__)

CONNECTOR_REGISTRY = {
    "ibge_sidra": IbgeConnector,
    "inep": InepConnector,
    "datasus": DatasusConnector,
    "snis_sinisa": SnisConnector,
    "tse": TseConnector,
}


async def _run_connector(connector_name: str, ano: int) -> dict[str, object]:
    cls = CONNECTOR_REGISTRY[connector_name]
    connector = cls()
    async with AsyncSessionLocal() as session:
        audit = await connector.ingest(session, ano=ano)
        return {
            "conector": audit.conector,
            "status": audit.status,
            "registros_processados": audit.registros_processados,
            "registros_ausentes": audit.registros_ausentes,
            "payload_md5": audit.payload_md5,
        }


@celery_app.task(name="ogmb.ingest_connector")
def ingest_connector_task(connector_name: str, ano: int = 2024) -> dict[str, object]:
    return asyncio.run(_run_connector(connector_name, ano))


@celery_app.task(name="ogmb.ingest_all_official_connectors")
def ingest_all_official_connectors(ano: int = 2024) -> list[dict[str, object]]:
    results: list[dict[str, object]] = []
    for name in CONNECTOR_REGISTRY:
        try:
            results.append(asyncio.run(_run_connector(name, ano)))
        except Exception as exc:
            logger.exception("Falha ao executar conector %s: %s", name, exc)
            results.append({"conector": name, "status": "ERRO", "erro": str(exc)})
    return results
