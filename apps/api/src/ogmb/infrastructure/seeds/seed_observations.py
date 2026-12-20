from __future__ import annotations

import hashlib
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ogmb.infrastructure.db.models.municipality import Municipality
from ogmb.infrastructure.db.models.observation import IndicatorObservation
from ogmb.infrastructure.db.models.ods import Indicator

YEARS = (2019, 2020, 2021, 2022, 2023, 2024)


def _hash_float(key: str) -> float:
    digest = hashlib.md5(key.encode("utf-8")).hexdigest()
    return int(digest[:8], 16) / 0xFFFFFFFF


def _baseline_value(code: str, porte: str, idhm: float, ano: int, jitter: float) -> Decimal:
    t = ano - 2019
    if code == "IND_01":  # Mortalidade infantil (por 1.000 NV, menor é melhor)
        base = 24.5 if porte == "pequeno" else (19.0 if porte == "medio" else 14.5)
        val = max(6.5, base - (idhm - 0.50) * 20.0 - t * 0.45 + (jitter - 0.5) * 4.5)
    elif code == "IND_02":  # Mães adolescentes (por 1.000 NV)
        base = 235.0 if porte == "pequeno" else (195.0 if porte == "medio" else 150.0)
        val = max(80.0, base - t * 2.8 + (jitter - 0.5) * 32.0)
    elif code == "IND_03":  # Cobertura APS (%)
        base = 64.0 if porte == "pequeno" else (72.0 if porte == "medio" else 76.0)
        val = min(100.0, max(32.0, base + t * 2.1 + (jitter - 0.5) * 18.0))
    elif code == "IND_04":  # IDEB anos finais (0-10)
        base = 3.8 if porte == "pequeno" else (4.4 if porte == "medio" else 4.9)
        val = min(7.8, max(2.8, base + (idhm - 0.50) * 3.5 + t * 0.12 + (jitter - 0.5) * 0.8))
    elif code == "IND_05":  # Escolas com infra básica (%)
        base = 34.0 if porte == "pequeno" else (56.0 if porte == "medio" else 78.0)
        val = min(100.0, max(12.0, base + t * 2.4 + (jitter - 0.5) * 20.0))
    elif code == "IND_06":  # Atendimento de água (%)
        base = 36.0 if porte == "pequeno" else (54.0 if porte == "medio" else 72.0)
        val = min(100.0, max(14.0, base + t * 1.9 + (jitter - 0.5) * 18.0))
    elif code == "IND_07":  # Coleta e tratamento de esgoto (%)
        base = 8.5 if porte == "pequeno" else (19.0 if porte == "medio" else 34.0)
        val = min(92.0, max(2.0, base + t * 1.6 + (jitter - 0.5) * 14.0))
    else:  # IND_08 Vereadoras eleitas (%) - controle padrão-ouro
        base = 16.5 + (jitter - 0.5) * 16.0
        val = min(46.0, max(0.0, base))
    return Decimal(f"{val:.2f}")


def _official_presence_probability(code: str, porte: str, ano: int) -> float:
    """Reproduz o padrão científico MAR/MNAR: grandes mais completos, pequenos com mais lacunas."""
    if code == "IND_08":  # TSE controle padrão-ouro: 100% presente
        return 1.0
    if code == "IND_04" and ano % 2 == 0:
        # SAEB é bienal; anos pares têm menor publicação oficial
        base = {"grande": 0.72, "medio": 0.45, "pequeno": 0.25}[porte]
    elif code in ("IND_06", "IND_07"):
        base = {"grande": 0.88, "medio": 0.62, "pequeno": 0.36}[porte]
    else:
        base = {"grande": 0.94, "medio": 0.78, "pequeno": 0.56}[porte]
    if ano == 2024:
        base -= 0.08
    return max(0.15, min(1.0, base))


async def seed_pilot_observations(session: AsyncSession) -> int:
    """Popula observações piloto (2019–2024) com Honestidade Epistemológica."""
    municipalities = (await session.execute(select(Municipality))).scalars().all()
    indicators = (
        (await session.execute(select(Indicator).where(Indicator.is_piloto.is_(True))))
        .scalars()
        .all()
    )
    if not municipalities or not indicators:
        return 0

    existing_keys = {
        (row[0], row[1], row[2], row[3])
        for row in (
            await session.execute(
                select(
                    IndicatorObservation.municipio_id,
                    IndicatorObservation.indicator_id,
                    IndicatorObservation.ano,
                    IndicatorObservation.origem,
                )
            )
        ).all()
    }

    batch: list[IndicatorObservation] = []
    for mun in municipalities:
        idhm = float(mun.idhm) if mun.idhm is not None else 0.55
        for ind in indicators:
            code = ind.codigo_indicador
            for ano in YEARS:
                h_pres = _hash_float(f"{mun.codigo_ibge}:{code}:{ano}:pres")
                h_val = _hash_float(f"{mun.codigo_ibge}:{code}:{ano}:val")
                h_mode = _hash_float(f"{mun.codigo_ibge}:{code}:{ano}:mode")

                val = _baseline_value(code, mun.porte_estrato, idhm, ano, h_val)
                p_off = _official_presence_probability(code, mun.porte_estrato, ano)

                if h_pres <= p_off:
                    origem = "OFICIAL"
                    disp = "PRESENTE"
                    valor = val
                    inf = None
                    sup = None
                    prob_cal = None
                    fonte = f"{ind.fonte_oficial_primaria} ({ano})"
                    modelo_v = None
                elif h_mode < 0.42:
                    origem = "RAG_RECUPERADO"
                    disp = "AUSENTE_NAO_DIVULGADO"
                    valor = val
                    inf = None
                    sup = None
                    prob_cal = Decimal(f"{(0.78 + h_val * 0.19):.4f}")
                    fonte = ind.documento_alvo_rag or "Relatório Municipal Auditado"
                    modelo_v = "rag-a4-v1.0"
                elif h_mode < 0.80:
                    origem = "ESTIMADO"
                    disp = (
                        "AUSENTE_SIGILO_ESTATISTICO"
                        if (mun.porte_estrato == "pequeno" and code in ("IND_01", "IND_02"))
                        else "AUSENTE_NAO_DIVULGADO"
                    )
                    spread = Decimal(f"{max(0.5, float(val) * 0.14):.2f}")
                    valor = val
                    inf = max(Decimal("0.00"), val - spread)
                    max_cap = Decimal("10.00") if code == "IND_04" else Decimal("100.00")
                    sup = (
                        val + spread if code in ("IND_01", "IND_02") else min(max_cap, val + spread)
                    )
                    prob_cal = None
                    fonte = "Estimador A1 (MissForest / Predição Conforme 90%)"
                    modelo_v = "a1-conformal-v1.0"
                else:
                    origem = "SEM_DADO"
                    disp = "AUSENTE_SEM_COLETA"
                    valor = None
                    inf = None
                    sup = None
                    prob_cal = None
                    fonte = "Lacuna explícita registrada (abstenção metódica)"
                    modelo_v = None

                key = (mun.id, ind.id, ano, origem)
                if key in existing_keys:
                    continue
                existing_keys.add(key)

                batch.append(
                    IndicatorObservation(
                        municipio_id=mun.id,
                        indicator_id=ind.id,
                        ano=ano,
                        valor_numerico=valor,
                        origem=origem,
                        disponibilidade_oficial=disp,
                        status_publicacao="PUBLICADO",
                        intervalo_inf=inf,
                        intervalo_sup=sup,
                        nivel_confianca_alpha=Decimal("0.100"),
                        prob_calibrada=prob_cal,
                        sinais_verificacao=(
                            {
                                "phi_1_rerank": round(0.75 + h_val * 0.2, 3),
                                "phi_2_conf_llm": round(0.78 + h_pres * 0.18, 3),
                                "phi_3_coerencia_a4": 1.0,
                                "phi_4_distancia_texto": round(0.88 + h_mode * 0.1, 3),
                                "phi_5_densidade_pagina": round(0.65 + h_val * 0.3, 3),
                                "phi_6_consistencia_temporal": round(0.72 + h_pres * 0.22, 3),
                            }
                            if origem == "RAG_RECUPERADO"
                            else None
                        ),
                        fonte_detalhe=fonte,
                        modelo_versao=modelo_v,
                        prompt_versao="extract-ods-v1.0" if origem == "RAG_RECUPERADO" else None,
                    )
                )

    if batch:
        session.add_all(batch)
        await session.commit()
    return len(batch)
