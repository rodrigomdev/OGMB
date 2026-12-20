from __future__ import annotations

from collections import defaultdict
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ogmb.infrastructure.db.models.municipality import Municipality
from ogmb.infrastructure.db.models.observation import IndicatorObservation
from ogmb.infrastructure.db.models.ods import Indicator, OdsGoal, ThematicAxis


def _pick_best_observation(
    observations: list[IndicatorObservation],
) -> IndicatorObservation | None:
    if not observations:
        return None
    priority = {"OFICIAL": 0, "RAG_RECUPERADO": 1, "ESTIMADO": 2, "SEM_DADO": 3}
    return sorted(observations, key=lambda o: priority.get(o.origem, 99))[0]


def _classify_level(pct_oficial_ou_rag: float) -> str:
    if pct_oficial_ou_rag >= 75.0:
        return "alto"
    if pct_oficial_ou_rag >= 50.0:
        return "moderado"
    return "em_recuperacao"


async def compute_municipality_completeness_map(
    session: AsyncSession,
    ano: int = 2024,
) -> dict[str, dict[str, Any]]:
    """Calcula a completude e fonte predominante para todos os municípios em um ano."""
    obs_rows = (
        (await session.execute(select(IndicatorObservation).where(IndicatorObservation.ano == ano)))
        .scalars()
        .all()
    )
    pilot_indicators = (
        (await session.execute(select(Indicator).where(Indicator.is_piloto.is_(True))))
        .scalars()
        .all()
    )
    total_inds = max(1, len(pilot_indicators))

    grouped: dict[Any, dict[Any, list[IndicatorObservation]]] = defaultdict(
        lambda: defaultdict(list)
    )
    for obs in obs_rows:
        grouped[obs.municipio_id][obs.indicator_id].append(obs)

    result: dict[str, dict[str, Any]] = {}
    municipalities = (await session.execute(select(Municipality))).scalars().all()
    for mun in municipalities:
        counts = {"OFICIAL": 0, "RAG_RECUPERADO": 0, "ESTIMADO": 0, "SEM_DADO": 0}
        by_ind = grouped.get(mun.id, {})
        for ind in pilot_indicators:
            best = _pick_best_observation(by_ind.get(ind.id, []))
            if best is None:
                counts["SEM_DADO"] += 1
            else:
                counts[best.origem] = counts.get(best.origem, 0) + 1

        pct_oficial = round((counts["OFICIAL"] / total_inds) * 100.0, 1)
        pct_rag = round((counts["RAG_RECUPERADO"] / total_inds) * 100.0, 1)
        pct_coberto = round(pct_oficial + pct_rag, 1)
        predominante = max(
            ("OFICIAL", "RAG_RECUPERADO", "ESTIMADO", "SEM_DADO"),
            key=lambda k: (
                counts[k],
                -("OFICIAL", "RAG_RECUPERADO", "ESTIMADO", "SEM_DADO").index(k),
            ),
        )
        result[mun.codigo_ibge] = {
            "total_indicadores": total_inds,
            "oficiais": counts["OFICIAL"],
            "rag_recuperados": counts["RAG_RECUPERADO"],
            "estimados": counts["ESTIMADO"],
            "sem_dado": counts["SEM_DADO"],
            "completude_oficial_pct": pct_oficial,
            "completude_pct": pct_coberto,
            "nivel": _classify_level(pct_coberto),
            "fonte_predominante": predominante,
        }
    return result


async def build_municipality_gaps(
    session: AsyncSession,
    municipio: Municipality,
) -> dict[str, Any]:
    indicators = (
        (
            await session.execute(
                select(Indicator)
                .where(Indicator.is_piloto.is_(True))
                .order_by(Indicator.codigo_indicador)
            )
        )
        .scalars()
        .all()
    )
    axes_by_id = {ax.id: ax for ax in (await session.execute(select(ThematicAxis))).scalars().all()}
    obs_rows = (
        (
            await session.execute(
                select(IndicatorObservation).where(
                    IndicatorObservation.municipio_id == municipio.id
                )
            )
        )
        .scalars()
        .all()
    )

    years = sorted({o.ano for o in obs_rows}) or [2019, 2020, 2021, 2022, 2023, 2024]
    by_ind_year: dict[tuple[Any, int], list[IndicatorObservation]] = defaultdict(list)
    for o in obs_rows:
        by_ind_year[(o.indicator_id, o.ano)].append(o)

    matrix: list[dict[str, Any]] = []
    axis_stats: dict[str, dict[str, int]] = defaultdict(
        lambda: {"total": 0, "oficial": 0, "rag": 0, "estimado": 0, "sem_dado": 0}
    )

    for ind in indicators:
        axis_slug = axes_by_id[ind.eixo_id].slug
        cells: list[dict[str, Any]] = []
        for ano in years:
            best = _pick_best_observation(by_ind_year.get((ind.id, ano), []))
            axis_stats[axis_slug]["total"] += 1
            if best is None:
                origem = "SEM_DADO"
                disp = "AUSENTE_SEM_COLETA"
                valor = None
                axis_stats[axis_slug]["sem_dado"] += 1
            else:
                origem = best.origem
                disp = best.disponibilidade_oficial
                valor = float(best.valor_numerico) if best.valor_numerico is not None else None
                if origem == "OFICIAL":
                    axis_stats[axis_slug]["oficial"] += 1
                elif origem == "RAG_RECUPERADO":
                    axis_stats[axis_slug]["rag"] += 1
                elif origem == "ESTIMADO":
                    axis_stats[axis_slug]["estimado"] += 1
                else:
                    axis_stats[axis_slug]["sem_dado"] += 1

            cells.append(
                {
                    "ano": ano,
                    "origem": origem,
                    "disponibilidade_oficial": disp,
                    "valor": valor,
                }
            )

        matrix.append(
            {
                "codigo_indicador": ind.codigo_indicador,
                "nome": ind.nome,
                "eixo": axis_slug,
                "fonte_oficial_primaria": ind.fonte_oficial_primaria,
                "unidade": ind.unidade,
                "celulas": cells,
            }
        )

    resumo_eixos = []
    for slug, st in axis_stats.items():
        tot = max(1, st["total"])
        resumo_eixos.append(
            {
                "eixo": slug,
                "total_celulas": st["total"],
                "oficiais": st["oficial"],
                "rag_recuperados": st["rag"],
                "estimados": st["estimado"],
                "sem_dado": st["sem_dado"],
                "taxa_oficial_pct": round((st["oficial"] / tot) * 100.0, 1),
                "taxa_incompletude_oficial_pct": round(((tot - st["oficial"]) / tot) * 100.0, 1),
            }
        )

    return {
        "municipio": {
            "codigo_ibge": municipio.codigo_ibge,
            "nome": municipio.nome,
            "porte_estrato": municipio.porte_estrato,
            "regiao_integracao": municipio.regiao_integracao,
        },
        "anos": years,
        "matriz": matrix,
        "resumo_eixos": resumo_eixos,
    }


async def build_municipality_dashboard(
    session: AsyncSession,
    municipio: Municipality,
    ano: int = 2024,
) -> dict[str, Any]:
    axes = (await session.execute(select(ThematicAxis).order_by(ThematicAxis.id))).scalars().all()
    ods_goals = (await session.execute(select(OdsGoal).order_by(OdsGoal.numero))).scalars().all()
    indicators = (
        (await session.execute(select(Indicator).order_by(Indicator.codigo_indicador)))
        .scalars()
        .all()
    )
    obs_rows = (
        (
            await session.execute(
                select(IndicatorObservation).where(
                    IndicatorObservation.municipio_id == municipio.id,
                    IndicatorObservation.ano == ano,
                )
            )
        )
        .scalars()
        .all()
    )

    obs_by_ind: dict[Any, list[IndicatorObservation]] = defaultdict(list)
    for o in obs_rows:
        obs_by_ind[o.indicator_id].append(o)

    inds_by_ods: dict[int, list[Indicator]] = defaultdict(list)
    for ind in indicators:
        inds_by_ods[ind.ods_id].append(ind)

    ods_by_axis: dict[int, list[OdsGoal]] = defaultdict(list)
    for goal in ods_goals:
        ods_by_axis[goal.eixo_id].append(goal)

    totals = {"OFICIAL": 0, "RAG_RECUPERADO": 0, "ESTIMADO": 0, "SEM_DADO": 0}
    eixos_payload: list[dict[str, Any]] = []

    for axis in axes:
        ods_payload: list[dict[str, Any]] = []
        for goal in ods_by_axis.get(axis.id, []):
            ind_payload: list[dict[str, Any]] = []
            for ind in inds_by_ods.get(goal.id, []):
                best = _pick_best_observation(obs_by_ind.get(ind.id, []))
                if best is None:
                    origem = "SEM_DADO"
                    valor = None
                    intervalo = None
                    prob_cal = None
                    fonte = "Sem registro disponível"
                    disp = "AUSENTE_SEM_COLETA"
                    modelo_versao = None
                else:
                    origem = best.origem
                    valor = float(best.valor_numerico) if best.valor_numerico is not None else None
                    intervalo = (
                        [float(best.intervalo_inf), float(best.intervalo_sup)]
                        if best.intervalo_inf is not None and best.intervalo_sup is not None
                        else None
                    )
                    prob_cal = (
                        float(best.prob_calibrada) if best.prob_calibrada is not None else None
                    )
                    fonte = best.fonte_detalhe or ind.fonte_oficial_primaria
                    disp = best.disponibilidade_oficial
                    modelo_versao = best.modelo_versao

                totals[origem] = totals.get(origem, 0) + 1
                ind_payload.append(
                    {
                        "id": str(ind.id),
                        "codigo": ind.codigo_indicador,
                        "nome": ind.nome,
                        "valor": valor,
                        "unidade": ind.unidade,
                        "polaridade": ind.polaridade,
                        "origem": origem,
                        "disponibilidade_oficial": disp,
                        "intervalo_conforme": intervalo,
                        "prob_calibrada": prob_cal,
                        "fonte": fonte,
                        "modelo_versao": modelo_versao,
                        "is_piloto": ind.is_piloto,
                    }
                )

            ods_payload.append(
                {
                    "ods_numero": goal.numero,
                    "titulo": goal.titulo,
                    "cor_hex": goal.cor_hex,
                    "is_nacional": goal.is_nacional,
                    "indicadores": ind_payload,
                }
            )

        eixos_payload.append(
            {
                "slug": axis.slug,
                "nome": axis.nome,
                "cor_hex": axis.cor_hex,
                "ods": ods_payload,
            }
        )

    return {
        "municipio": {
            "id": str(municipio.id),
            "codigo_ibge": municipio.codigo_ibge,
            "nome": municipio.nome,
            "uf": municipio.uf,
            "microrregiao": municipio.microrregiao,
            "mesorregiao": municipio.mesorregiao,
            "regiao_integracao": municipio.regiao_integracao,
            "populacao": municipio.populacao,
            "porte_estrato": municipio.porte_estrato,
            "idhm": float(municipio.idhm) if municipio.idhm is not None else None,
            "pib_per_capita": (
                float(municipio.pib_per_capita) if municipio.pib_per_capita is not None else None
            ),
        },
        "ano_referencia": ano,
        "grandezas": {
            "total_indicadores_catalogo": len(indicators),
            "oficiais_coletados": totals["OFICIAL"],
            "rag_recuperados": totals["RAG_RECUPERADO"],
            "estimados_cientificamente": totals["ESTIMADO"],
            "abstencoes_declaradas": totals["SEM_DADO"],
        },
        "eixos": eixos_payload,
    }


async def build_overview_stats(session: AsyncSession, ano: int = 2024) -> dict[str, Any]:
    municipalities = (await session.execute(select(Municipality))).scalars().all()
    ods_count = len((await session.execute(select(OdsGoal))).scalars().all())
    comp_map = await compute_municipality_completeness_map(session, ano=ano)

    total_cells = 0
    totals = {"oficiais": 0, "rag": 0, "estimados": 0, "sem_dado": 0}
    by_porte: dict[str, dict[str, int]] = defaultdict(
        lambda: {
            "municipios": 0,
            "oficiais": 0,
            "rag": 0,
            "estimados": 0,
            "sem_dado": 0,
            "total": 0,
        }
    )

    for mun in municipalities:
        st = comp_map[mun.codigo_ibge]
        total_cells += st["total_indicadores"]
        totals["oficiais"] += st["oficiais"]
        totals["rag"] += st["rag_recuperados"]
        totals["estimados"] += st["estimados"]
        totals["sem_dado"] += st["sem_dado"]

        p = by_porte[mun.porte_estrato]
        p["municipios"] += 1
        p["total"] += st["total_indicadores"]
        p["oficiais"] += st["oficiais"]
        p["rag"] += st["rag_recuperados"]
        p["estimados"] += st["estimados"]
        p["sem_dado"] += st["sem_dado"]

    denom = max(1, total_cells)
    estratos = []
    for porte in ("pequeno", "medio", "grande"):
        p = by_porte.get(porte)
        if not p:
            continue
        p_tot = max(1, p["total"])
        estratos.append(
            {
                "porte_estrato": porte,
                "municipios": p["municipios"],
                "pct_oficial": round((p["oficiais"] / p_tot) * 100.0, 1),
                "pct_rag": round((p["rag"] / p_tot) * 100.0, 1),
                "pct_estimado": round((p["estimados"] / p_tot) * 100.0, 1),
                "pct_sem_dado": round((p["sem_dado"] / p_tot) * 100.0, 1),
            }
        )

    return {
        "ano_referencia": ano,
        "total_municipios": len(municipalities),
        "total_ods": ods_count,
        "pct_oficiais": round((totals["oficiais"] / denom) * 100.0, 1),
        "pct_rag_recuperados": round((totals["rag"] / denom) * 100.0, 1),
        "pct_estimados": round((totals["estimados"] / denom) * 100.0, 1),
        "pct_sem_dado": round((totals["sem_dado"] / denom) * 100.0, 1),
        "por_porte": estratos,
    }
