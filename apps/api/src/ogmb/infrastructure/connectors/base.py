from __future__ import annotations

import hashlib
import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from ogmb.infrastructure.db.models.municipality import Municipality
from ogmb.infrastructure.db.models.observation import IndicatorObservation, IngestionAuditLog
from ogmb.infrastructure.db.models.ods import Indicator

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class FetchedObservation:
    codigo_ibge: str
    codigo_indicador: str
    ano: int
    valor_numerico: Decimal | None
    disponibilidade_oficial: str = "PRESENTE"
    fonte_detalhe: str | None = None


class TransientConnectorError(RuntimeError):
    """Erro transitório (HTTP 429 / 5xx) elegível para retry com backoff exponencial."""


class BaseConnector(ABC):
    """Classe base para conectores de dados oficiais (RF06, RF07, RF09)."""

    name: str = "base"
    base_url: str = ""
    timeout_seconds: float = 20.0

    def __init__(self, client: httpx.AsyncClient | None = None) -> None:
        self._external_client = client

    @abstractmethod
    def build_endpoint_url(self, ano: int) -> str:
        """Retorna a URL do recurso oficial para o ano informado."""

    @abstractmethod
    def parse_payload(self, payload: Any, ano: int) -> list[FetchedObservation]:
        """Converte o payload bruto da API oficial em observações normalizadas."""

    @retry(
        reraise=True,
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=0.5, min=0.2, max=4.0),
        retry=retry_if_exception_type((TransientConnectorError, httpx.TransportError)),
    )
    async def fetch_raw(self, url: str) -> tuple[int, bytes, Any]:
        if self._external_client is not None:
            response = await self._external_client.get(url, timeout=self.timeout_seconds)
        else:
            async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
                response = await client.get(url)

        if response.status_code in (429, 500, 502, 503, 504):
            raise TransientConnectorError(f"{self.name}: HTTP {response.status_code} em {url}")
        response.raise_for_status()
        raw_bytes = response.content
        return response.status_code, raw_bytes, response.json()

    async def ingest(self, session: AsyncSession, ano: int) -> IngestionAuditLog:
        url = self.build_endpoint_url(ano)
        try:
            http_status, raw_bytes, payload = await self.fetch_raw(url)
            checksum = hashlib.md5(raw_bytes).hexdigest()
            parsed = self.parse_payload(payload, ano)
        except Exception as exc:
            log = IngestionAuditLog(
                conector=self.name,
                endpoint_url=url,
                http_status=None,
                payload_md5=None,
                registros_processados=0,
                registros_ausentes=0,
                status="ERRO",
                detalhes={"erro": str(exc)},
            )
            session.add(log)
            await session.commit()
            raise

        mun_map = {
            m.codigo_ibge: m.id
            for m in (await session.execute(select(Municipality))).scalars().all()
        }
        ind_map = {
            i.codigo_indicador: i.id
            for i in (await session.execute(select(Indicator))).scalars().all()
        }

        processed = 0
        missing = 0
        for item in parsed:
            mun_id = mun_map.get(item.codigo_ibge)
            ind_id = ind_map.get(item.codigo_indicador)
            if mun_id is None or ind_id is None:
                continue

            stmt = select(IndicatorObservation).where(
                IndicatorObservation.municipio_id == mun_id,
                IndicatorObservation.indicator_id == ind_id,
                IndicatorObservation.ano == item.ano,
                IndicatorObservation.origem == "OFICIAL",
            )
            existing = (await session.execute(stmt)).scalar_one_or_none()
            is_missing = item.valor_numerico is None or item.disponibilidade_oficial != "PRESENTE"
            if is_missing:
                missing += 1

            if existing is not None:
                existing.valor_numerico = item.valor_numerico
                existing.disponibilidade_oficial = item.disponibilidade_oficial
                existing.fonte_detalhe = item.fonte_detalhe or self.name
                existing.status_publicacao = "PUBLICADO"
            else:
                obs = IndicatorObservation(
                    municipio_id=mun_id,
                    indicator_id=ind_id,
                    ano=item.ano,
                    valor_numerico=item.valor_numerico,
                    origem="OFICIAL",
                    disponibilidade_oficial=item.disponibilidade_oficial,
                    status_publicacao="PUBLICADO",
                    fonte_detalhe=item.fonte_detalhe or self.name,
                )
                session.add(obs)
            processed += 1

        audit = IngestionAuditLog(
            conector=self.name,
            endpoint_url=url,
            http_status=http_status,
            payload_md5=checksum,
            registros_processados=processed,
            registros_ausentes=missing,
            status="SUCESSO",
            detalhes={"ano": ano, "total_recebido": len(parsed)},
        )
        session.add(audit)
        await session.commit()
        await session.refresh(audit)
        return audit
