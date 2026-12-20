from __future__ import annotations

from decimal import Decimal
from typing import Any

from ogmb.infrastructure.connectors.base import BaseConnector, FetchedObservation


class IbgeConnector(BaseConnector):
    name = "ibge_sidra"
    base_url = "https://servicodados.ibge.gov.br/api/v3/agregados"

    def build_endpoint_url(self, ano: int) -> str:
        # Agregado 6579 (Estimativas de População) para municípios do Pará (N6[N3[15]])
        return f"{self.base_url}/6579/periodos/{ano}/variaveis/9324?localidades=N6[N3[15]]"

    def parse_payload(self, payload: Any, ano: int) -> list[FetchedObservation]:
        items: list[FetchedObservation] = []
        if not isinstance(payload, list):
            return items
        for block in payload:
            for resultado in block.get("resultados", []):
                for serie_obj in resultado.get("series", []):
                    loc = serie_obj.get("localidade", {})
                    cod = str(loc.get("id", ""))
                    raw_val = (serie_obj.get("serie") or {}).get(str(ano))
                    if raw_val in (None, "-", "...", "X"):
                        items.append(
                            FetchedObservation(
                                codigo_ibge=cod,
                                codigo_indicador="IND_03",
                                ano=ano,
                                valor_numerico=None,
                                disponibilidade_oficial="AUSENTE_NAO_DIVULGADO",
                                fonte_detalhe="IBGE/SIDRA",
                            )
                        )
                    else:
                        items.append(
                            FetchedObservation(
                                codigo_ibge=cod,
                                codigo_indicador="IND_03",
                                ano=ano,
                                valor_numerico=Decimal(str(raw_val)),
                                disponibilidade_oficial="PRESENTE",
                                fonte_detalhe="IBGE/SIDRA",
                            )
                        )
        return items


class InepConnector(BaseConnector):
    name = "inep"
    base_url = "https://api.inep.gov.br/ogmb/v1"

    def build_endpoint_url(self, ano: int) -> str:
        return f"{self.base_url}/indicadores?uf=PA&ano={ano}"

    def parse_payload(self, payload: Any, ano: int) -> list[FetchedObservation]:
        rows = payload.get("items", []) if isinstance(payload, dict) else []
        out: list[FetchedObservation] = []
        for row in rows:
            val = row.get("valor")
            out.append(
                FetchedObservation(
                    codigo_ibge=str(row["codigo_ibge"]),
                    codigo_indicador=str(row.get("codigo_indicador", "IND_04")),
                    ano=ano,
                    valor_numerico=Decimal(str(val)) if val is not None else None,
                    disponibilidade_oficial=(
                        "PRESENTE"
                        if val is not None
                        else row.get("motivo", "AUSENTE_NAO_DIVULGADO")
                    ),
                    fonte_detalhe="INEP (Censo Escolar / SAEB)",
                )
            )
        return out


class DatasusConnector(BaseConnector):
    name = "datasus"
    base_url = "https://apidadosabertos.saude.gov.br/ogmb/v1"

    def build_endpoint_url(self, ano: int) -> str:
        return f"{self.base_url}/indicadores?uf=PA&ano={ano}"

    def parse_payload(self, payload: Any, ano: int) -> list[FetchedObservation]:
        rows = payload.get("items", []) if isinstance(payload, dict) else []
        out: list[FetchedObservation] = []
        for row in rows:
            val = row.get("valor")
            out.append(
                FetchedObservation(
                    codigo_ibge=str(row["codigo_ibge"]),
                    codigo_indicador=str(row.get("codigo_indicador", "IND_01")),
                    ano=ano,
                    valor_numerico=Decimal(str(val)) if val is not None else None,
                    disponibilidade_oficial=(
                        "PRESENTE"
                        if val is not None
                        else row.get("motivo", "AUSENTE_SIGILO_ESTATISTICO")
                    ),
                    fonte_detalhe="DATASUS (SIM / SINASC / SISAB)",
                )
            )
        return out


class SnisConnector(BaseConnector):
    name = "snis_sinisa"
    base_url = "https://api.sinisa.gov.br/ogmb/v1"

    def build_endpoint_url(self, ano: int) -> str:
        return f"{self.base_url}/saneamento?uf=PA&ano={ano}"

    def parse_payload(self, payload: Any, ano: int) -> list[FetchedObservation]:
        rows = payload.get("items", []) if isinstance(payload, dict) else []
        out: list[FetchedObservation] = []
        for row in rows:
            val = row.get("valor")
            out.append(
                FetchedObservation(
                    codigo_ibge=str(row["codigo_ibge"]),
                    codigo_indicador=str(row.get("codigo_indicador", "IND_06")),
                    ano=ano,
                    valor_numerico=Decimal(str(val)) if val is not None else None,
                    disponibilidade_oficial=(
                        "PRESENTE" if val is not None else row.get("motivo", "AUSENTE_SEM_COLETA")
                    ),
                    fonte_detalhe="SNIS / SINISA (Ministério das Cidades)",
                )
            )
        return out


class TseConnector(BaseConnector):
    name = "tse"
    base_url = "https://dadosabertos.tse.jus.br/api/3/ogmb"

    def build_endpoint_url(self, ano: int) -> str:
        return f"{self.base_url}/vereadoras?uf=PA&ano={ano}"

    def parse_payload(self, payload: Any, ano: int) -> list[FetchedObservation]:
        rows = payload.get("items", []) if isinstance(payload, dict) else []
        out: list[FetchedObservation] = []
        for row in rows:
            mulheres = row.get("vagas_mulheres")
            totais = row.get("vagas_totais")
            if mulheres is not None and totais:
                pct = Decimal(str(round((float(mulheres) / float(totais)) * 100.0, 2)))
                disp = "PRESENTE"
            else:
                raw_val = row.get("valor")
                pct = Decimal(str(raw_val)) if raw_val is not None else None
                disp = "PRESENTE" if pct is not None else "AUSENTE_NAO_DIVULGADO"
            out.append(
                FetchedObservation(
                    codigo_ibge=str(row["codigo_ibge"]),
                    codigo_indicador="IND_08",
                    ano=ano,
                    valor_numerico=pct,
                    disponibilidade_oficial=disp,
                    fonte_detalhe="TSE (Repositório de Dados Eleitorais)",
                )
            )
        return out
