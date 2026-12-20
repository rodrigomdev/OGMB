from __future__ import annotations

import json
import math
from decimal import Decimal
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ogmb.domain.entities.municipality import classify_porte_estrato, normalize_text
from ogmb.infrastructure.db.models.municipality import Municipality
from ogmb.infrastructure.db.models.ods import Indicator, OdsGoal, ThematicAxis

SEED_DATA_DIR = Path(__file__).parent / "data"

# 4 Eixos Temáticos (ESPEC seção 4.1)
THEMATIC_AXES_SEED: list[dict[str, str]] = [
    {
        "slug": "social",
        "nome": "Social",
        "descricao": (
            "Pobreza, segurança alimentar, saúde, educação, igualdade de gênero, "
            "redução das desigualdades e igualdade étnico-racial."
        ),
        "cor_hex": "#2563EB",
        "fundamento_legal": (
            "Lei nº 12.527/2011 (LAI); Lei nº 8.080/1990 (SUS); "
            "Lei nº 14.113/2020 (FUNDEB/VAAT/VAAR)."
        ),
        "impacto_fiscal": (
            "Condicionante de repasses do FUNDEB, critérios do VAAR, "
            "metas do PNE e transferências do FNS."
        ),
    },
    {
        "slug": "ambiental",
        "nome": "Ambiental",
        "descricao": (
            "Água potável, saneamento, consumo responsável, ação climática, "
            "vida na água e vida terrestre."
        ),
        "cor_hex": "#059669",
        "fundamento_legal": (
            "Lei nº 11.445/2007 e Lei nº 14.026/2020 (Marco do Saneamento); "
            "Lei nº 12.305/2010 (PNRS); ICMS Ecológico."
        ),
        "impacto_fiscal": (
            "Elegibilidade a recursos federais de saneamento, "
            "cálculo do ICMS Verde (Pará) e metas de resíduos."
        ),
    },
    {
        "slug": "economico",
        "nome": "Econômico",
        "descricao": (
            "Energia limpa, trabalho decente, indústria, inovação, "
            "infraestrutura e cidades sustentáveis."
        ),
        "cor_hex": "#D97706",
        "fundamento_legal": (
            "Lei nº 10.257/2001 (Estatuto da Cidade); "
            "EC nº 132/2023 (Reforma Tributária - CIB/SINTER)."
        ),
        "impacto_fiscal": (
            "Critérios para repasses da nova Cota-Parte do IBS, outorga onerosa "
            "e financiamento de infraestrutura urbana."
        ),
    },
    {
        "slug": "institucional",
        "nome": "Institucional",
        "descricao": (
            "Paz, justiça, eficácia das instituições públicas, transparência "
            "e parcerias para implementação."
        ),
        "cor_hex": "#4F46E5",
        "fundamento_legal": (
            "LC nº 101/2000 (LRF); Lei nº 12.527/2011 (LAI); "
            "Portarias STN/SICONFI; Código Eleitoral."
        ),
        "impacto_fiscal": (
            "Regularidade para emissão de garantias, transferências voluntárias "
            "e índices de transparência ativa."
        ),
    },
]

# 18 ODS (ONU 1-17 + ODS 18 Nacional de Igualdade Étnico-Racial)
ODS_GOALS_SEED: list[dict[str, Any]] = [
    {
        "numero": 1,
        "titulo": "Erradicação da Pobreza",
        "cor_hex": "#E5243B",
        "eixo": "social",
        "is_nacional": False,
    },
    {
        "numero": 2,
        "titulo": "Fome Zero e Agricultura Sustentável",
        "cor_hex": "#DDA63A",
        "eixo": "social",
        "is_nacional": False,
    },
    {
        "numero": 3,
        "titulo": "Saúde e Bem-Estar",
        "cor_hex": "#4C9F38",
        "eixo": "social",
        "is_nacional": False,
    },
    {
        "numero": 4,
        "titulo": "Educação de Qualidade",
        "cor_hex": "#C5192D",
        "eixo": "social",
        "is_nacional": False,
    },
    {
        "numero": 5,
        "titulo": "Igualdade de Gênero",
        "cor_hex": "#FF3A21",
        "eixo": "social",
        "is_nacional": False,
    },
    {
        "numero": 6,
        "titulo": "Água Potável e Saneamento",
        "cor_hex": "#26BDE2",
        "eixo": "ambiental",
        "is_nacional": False,
    },
    {
        "numero": 7,
        "titulo": "Energia Limpa e Acessível",
        "cor_hex": "#FCC30B",
        "eixo": "economico",
        "is_nacional": False,
    },
    {
        "numero": 8,
        "titulo": "Trabalho Decente e Crescimento Econômico",
        "cor_hex": "#A21942",
        "eixo": "economico",
        "is_nacional": False,
    },
    {
        "numero": 9,
        "titulo": "Indústria, Inovação e Infraestrutura",
        "cor_hex": "#FD6925",
        "eixo": "economico",
        "is_nacional": False,
    },
    {
        "numero": 10,
        "titulo": "Redução das Desigualdades",
        "cor_hex": "#DD1367",
        "eixo": "social",
        "is_nacional": False,
    },
    {
        "numero": 11,
        "titulo": "Cidades e Comunidades Sustentáveis",
        "cor_hex": "#FD9D24",
        "eixo": "economico",
        "is_nacional": False,
    },
    {
        "numero": 12,
        "titulo": "Consumo e Produção Responsáveis",
        "cor_hex": "#BF8B2E",
        "eixo": "ambiental",
        "is_nacional": False,
    },
    {
        "numero": 13,
        "titulo": "Ação Contra a Mudança Global do Clima",
        "cor_hex": "#3F7E44",
        "eixo": "ambiental",
        "is_nacional": False,
    },
    {
        "numero": 14,
        "titulo": "Vida na Água",
        "cor_hex": "#0A97D9",
        "eixo": "ambiental",
        "is_nacional": False,
    },
    {
        "numero": 15,
        "titulo": "Vida Terrestre",
        "cor_hex": "#56C02B",
        "eixo": "ambiental",
        "is_nacional": False,
    },
    {
        "numero": 16,
        "titulo": "Paz, Justiça e Instituições Eficazes",
        "cor_hex": "#00689D",
        "eixo": "institucional",
        "is_nacional": False,
    },
    {
        "numero": 17,
        "titulo": "Parcerias e Meios de Implementação",
        "cor_hex": "#19486A",
        "eixo": "institucional",
        "is_nacional": False,
    },
    {
        "numero": 18,
        "titulo": "Igualdade Étnico-Racial",
        "cor_hex": "#6B1D3B",
        "eixo": "social",
        "is_nacional": True,
    },
]

# 8 Indicadores Piloto (ESPEC seção 4.2)
PILOT_INDICATORS_SEED: list[dict[str, Any]] = [
    {
        "codigo_indicador": "IND_01",
        "ods_numero": 3,
        "eixo": "social",
        "nome": "Taxa de Mortalidade Infantil",
        "descricao": "Óbitos de menores de 1 ano por 1.000 nascidos vivos.",
        "fonte_oficial_primaria": "DATASUS (SIM e SINASC)",
        "documento_alvo_rag": (
            "Plano Municipal de Saúde (PMS) / Relatório Anual de Gestão (RAG-Saúde)"
        ),
        "unidade": "‰ (por 1.000 nascidos vivos)",
        "polaridade": "negativa",
        "obrigatoriedade": "obrigatorio",
        "regra_verificacao_a4": {
            "min": 0.0,
            "max": 150.0,
            "regra": "obitos_sim <= nascimentos_sinasc",
        },
        "is_piloto": True,
    },
    {
        "codigo_indicador": "IND_02",
        "ods_numero": 3,
        "eixo": "social",
        "nome": "Nascidos Vivos de Mães Adolescentes",
        "descricao": "Nascidos de mães com idade até 19 anos por 1.000 nascidos vivos.",
        "fonte_oficial_primaria": "DATASUS (SINASC)",
        "documento_alvo_rag": "Plano Municipal de Saúde (PMS) / Relatório Anual de Gestão",
        "unidade": "‰ (por 1.000 nascidos vivos)",
        "polaridade": "negativa",
        "obrigatoriedade": "obrigatorio",
        "regra_verificacao_a4": {"min": 0.0, "max": 450.0, "regra": "unidade_proporcao_ou_taxa"},
        "is_piloto": True,
    },
    {
        "codigo_indicador": "IND_03",
        "ods_numero": 3,
        "eixo": "social",
        "nome": "Cobertura da Atenção Primária à Saúde",
        "descricao": "Proporção (%) da população coberta por equipes de Atenção Primária à Saúde.",
        "fonte_oficial_primaria": "DATASUS (e-Gestor AB / SISAB)",
        "documento_alvo_rag": "Relatório Anual de Gestão (RAG-Saúde)",
        "unidade": "%",
        "polaridade": "positiva",
        "obrigatoriedade": "fiscal_critico",
        "regra_verificacao_a4": {"min": 0.0, "max": 100.0, "regra": "teto_tecnico_100"},
        "is_piloto": True,
    },
    {
        "codigo_indicador": "IND_04",
        "ods_numero": 4,
        "eixo": "social",
        "nome": "IDEB — Anos Finais do Ensino Fundamental",
        "descricao": "Índice de Desenvolvimento da Educação Básica (escala 0 a 10).",
        "fonte_oficial_primaria": "INEP (Censo Escolar e SAEB)",
        "documento_alvo_rag": "Relatórios de Monitoramento do Plano Municipal de Educação (PME)",
        "unidade": "Nota (0–10)",
        "polaridade": "positiva",
        "obrigatoriedade": "fiscal_critico",
        "regra_verificacao_a4": {"min": 0.0, "max": 10.0, "regra": "escala_saeb_aprovacao"},
        "is_piloto": True,
    },
    {
        "codigo_indicador": "IND_05",
        "ods_numero": 4,
        "eixo": "social",
        "nome": "Escolas com Infraestrutura Básica",
        "descricao": (
            "Proporção (%) de escolas municipais ativas com água, energia e internet simultâneos."
        ),
        "fonte_oficial_primaria": "INEP (Censo Escolar da Educação Básica)",
        "documento_alvo_rag": "Relatórios Anuais de Execução do PME",
        "unidade": "%",
        "polaridade": "positiva",
        "obrigatoriedade": "obrigatorio",
        "regra_verificacao_a4": {
            "min": 0.0,
            "max": 100.0,
            "regra": "agua AND energia AND internet",
        },
        "is_piloto": True,
    },
    {
        "codigo_indicador": "IND_06",
        "ods_numero": 6,
        "eixo": "ambiental",
        "nome": "Índice de Atendimento de Água",
        "descricao": "Proporção (%) da população total atendida com rede de distribuição de água.",
        "fonte_oficial_primaria": "Ministério das Cidades / SNIS / SINISA",
        "documento_alvo_rag": "Plano Municipal de Saneamento Básico (PMSB)",
        "unidade": "%",
        "polaridade": "positiva",
        "obrigatoriedade": "fiscal_critico",
        "regra_verificacao_a4": {"min": 0.0, "max": 100.0, "regra": "pop_atendida <= pop_ibge"},
        "is_piloto": True,
    },
    {
        "codigo_indicador": "IND_07",
        "ods_numero": 6,
        "eixo": "ambiental",
        "nome": "Índice de Coleta e Tratamento de Esgoto",
        "descricao": "Proporção (%) do esgoto gerado que recebe tratamento sanitário.",
        "fonte_oficial_primaria": "Ministério das Cidades / SNIS / SINISA",
        "documento_alvo_rag": "Plano Municipal de Saneamento Básico (PMSB)",
        "unidade": "%",
        "polaridade": "positiva",
        "obrigatoriedade": "fiscal_critico",
        "regra_verificacao_a4": {"min": 0.0, "max": 100.0, "regra": "tratamento <= coleta"},
        "is_piloto": True,
    },
    {
        "codigo_indicador": "IND_08",
        "ods_numero": 5,
        "eixo": "social",
        "nome": "Proporção de Vereadoras Eleitas (Controle)",
        "descricao": "Proporção (%) de cadeiras ocupadas por mulheres na Câmara Municipal.",
        "fonte_oficial_primaria": "TSE (Repositório de Dados Eleitorais)",
        "documento_alvo_rag": "Ata de Proclamação dos Resultados da JE / Portal da Câmara",
        "unidade": "%",
        "polaridade": "positiva",
        "obrigatoriedade": "obrigatorio",
        "regra_verificacao_a4": {"min": 0.0, "max": 100.0, "regra": "controle_padrao_ouro"},
        "is_piloto": True,
    },
]

# Mapeamento aproximado das microrregiões IBGE para as 12 Regiões de Integração do Pará
MICRORREGIAO_TO_REGIAO_INTEGRACAO: dict[str, str] = {
    "Belém": "Guajará",
    "Castanhal": "Guamá",
    "Cametá": "Tocantins",
    "Tomé-Açu": "Rio Capim",
    "Guamá": "Rio Capim",
    "Paragominas": "Rio Capim",
    "Bragantina": "Rio Caeté",
    "Salgado": "Rio Caeté",
    "Arari": "Marajó",
    "Furos de Breves": "Marajó",
    "Portel": "Marajó",
    "Santarém": "Baixo Amazonas",
    "Óbidos": "Baixo Amazonas",
    "Almeirim": "Baixo Amazonas",
    "Itaituba": "Tapajós",
    "Altamira": "Xingu",
    "Tucuruí": "Lago de Tucuruí",
    "Parauapebas": "Carajás",
    "Marabá": "Carajás",
    "Redenção": "Araguaia",
    "São Félix do Xingu": "Araguaia",
    "Conceição do Araguaia": "Araguaia",
}

# População de referência (Censo/Estimativa IBGE aproximada) para municípios conhecidos do PA
KNOWN_POPULATIONS: dict[str, tuple[int, float, float]] = {
    "1501402": (1303403, 0.746, 26500.0),  # Belém
    "1500800": (478778, 0.718, 17800.0),  # Ananindeua
    "1506807": (331942, 0.691, 21400.0),  # Santarém
    "1505536": (267836, 0.715, 118500.0),  # Parauapebas
    "1504208": (266532, 0.668, 49200.0),  # Marabá
    "1502400": (192256, 0.673, 21900.0),  # Castanhal
    "1500107": (158188, 0.628, 16500.0),  # Abaetetuba
    "1502103": (134730, 0.577, 11400.0),  # Cametá
    "1504422": (127430, 0.630, 21100.0),  # Marituba
    "1500602": (126279, 0.665, 29400.0),  # Altamira
    "1501709": (123081, 0.600, 14800.0),  # Bragança
    "1501303": (119204, 0.629, 27900.0),  # Barcarena
    "1503606": (116814, 0.640, 23600.0),  # Itaituba
    "1501808": (106968, 0.503, 9800.0),  # Breves
    "1505502": (105550, 0.645, 27100.0),  # Paragominas
    "1508100": (91306, 0.666, 42800.0),  # Tucuruí
    "1506138": (85597, 0.672, 31500.0),  # Redenção
    "1502152": (85223, 0.703, 189200.0),  # Canaã dos Carajás
    "1504703": (85390, 0.586, 19800.0),  # Moju
    "1508001": (67580, 0.586, 13900.0),  # Tomé-Açu
    "1500305": (26484, 0.489, 8900.0),  # Afuá
}


def _deterministic_stats(codigo_ibge: str) -> tuple[int, float, float]:
    """Gera valores demográficos/socioeconômicos determinísticos para municípios sem override."""
    if codigo_ibge in KNOWN_POPULATIONS:
        return KNOWN_POPULATIONS[codigo_ibge]
    seed = int(codigo_ibge[-4:])
    # Distribuição realista do Pará: maioria pequeno/médio porte
    bucket = seed % 10
    if bucket <= 4:
        pop = 6500 + (seed * 37) % 13000  # pequeno
        idhm = round(0.49 + ((seed % 14) * 0.008), 3)
        pib = round(9200.0 + ((seed % 20) * 650.0), 2)
    elif bucket <= 8:
        pop = 21000 + (seed * 131) % 62000  # medio
        idhm = round(0.55 + ((seed % 15) * 0.008), 3)
        pib = round(12800.0 + ((seed % 25) * 900.0), 2)
    else:
        pop = 101000 + (seed * 41) % 35000  # grande
        idhm = round(0.61 + ((seed % 10) * 0.009), 3)
        pib = round(21000.0 + ((seed % 20) * 1200.0), 2)
    return pop, idhm, pib


def _fallback_bbox_geometry(index: int) -> dict[str, Any]:
    """Polígono simplificado de fallback caso a malha GeoJSON externa não esteja disponível."""
    cols = 12
    row = index // cols
    col = index % cols
    lon0 = -57.5 + col * 0.9
    lat0 = -8.5 + row * 0.85
    lon1 = lon0 + 0.78
    lat1 = lat0 + 0.72
    return {
        "type": "Polygon",
        "coordinates": [
            [
                [round(lon0, 4), round(lat0, 4)],
                [round(lon1, 4), round(lat0, 4)],
                [round(lon1, 4), round(lat1, 4)],
                [round(lon0, 4), round(lat1, 4)],
                [round(lon0, 4), round(lat0, 4)],
            ]
        ],
    }


def _load_ibge_geojson_map() -> dict[str, dict[str, Any]]:
    geo_path = SEED_DATA_DIR / "para_geojson.json"
    if not geo_path.exists():
        return {}
    raw = json.loads(geo_path.read_text(encoding="utf-8-sig"))
    features = raw.get("features", [])
    result: dict[str, dict[str, Any]] = {}
    for feat in features:
        props = feat.get("properties") or {}
        codarea = str(props.get("codarea") or props.get("CD_MUN") or "")
        if codarea and feat.get("geometry"):
            result[codarea] = feat["geometry"]
    return result


def _extract_hierarchy(item: dict[str, Any]) -> tuple[str, str]:
    micro_obj = item.get("microrregiao") or {}
    micro_nome = micro_obj.get("nome") or "Não informado"
    meso_obj = micro_obj.get("mesorregiao") or {}
    meso_nome = meso_obj.get("nome") or "Pará"
    return str(micro_nome), str(meso_nome)


def _estimate_area(codigo_ibge: str, populacao: int) -> Decimal:
    seed = int(codigo_ibge[-3:])
    base = 850.0 + (seed * 21.7) % 14000.0
    if codigo_ibge == "1500602":  # Altamira (maior município do Brasil)
        base = 159533.33
    elif codigo_ibge == "1501402":  # Belém
        base = 1059.46
    return Decimal(f"{base:.2f}")


async def seed_thematic_axes_and_ods(session: AsyncSession) -> dict[str, Any]:
    existing_axes = {
        ax.slug: ax for ax in (await session.execute(select(ThematicAxis))).scalars().all()
    }
    for ax_data in THEMATIC_AXES_SEED:
        if ax_data["slug"] not in existing_axes:
            axis = ThematicAxis(**ax_data)
            session.add(axis)
            await session.flush()
            existing_axes[axis.slug] = axis

    existing_ods = {
        goal.numero: goal for goal in (await session.execute(select(OdsGoal))).scalars().all()
    }
    for ods_data in ODS_GOALS_SEED:
        numero = int(ods_data["numero"])
        if numero not in existing_ods:
            axis = existing_axes[ods_data["eixo"]]
            goal = OdsGoal(
                id=numero,
                numero=numero,
                titulo=ods_data["titulo"],
                descricao=f"ODS {numero}: {ods_data['titulo']}.",
                cor_hex=ods_data["cor_hex"],
                is_nacional=bool(ods_data["is_nacional"]),
                eixo_id=axis.id,
            )
            session.add(goal)
            await session.flush()
            existing_ods[numero] = goal

    existing_inds = {
        ind.codigo_indicador: ind
        for ind in (await session.execute(select(Indicator))).scalars().all()
    }
    for ind_data in PILOT_INDICATORS_SEED:
        code = ind_data["codigo_indicador"]
        if code not in existing_inds:
            goal = existing_ods[ind_data["ods_numero"]]
            axis = existing_axes[ind_data["eixo"]]
            ind = Indicator(
                codigo_indicador=code,
                ods_id=goal.id,
                eixo_id=axis.id,
                nome=ind_data["nome"],
                descricao=ind_data["descricao"],
                fonte_oficial_primaria=ind_data["fonte_oficial_primaria"],
                documento_alvo_rag=ind_data["documento_alvo_rag"],
                unidade=ind_data["unidade"],
                polaridade=ind_data["polaridade"],
                obrigatoriedade=ind_data["obrigatoriedade"],
                regra_verificacao_a4=ind_data["regra_verificacao_a4"],
                versao="1.0",
                is_piloto=bool(ind_data["is_piloto"]),
            )
            session.add(ind)
            await session.flush()
            existing_inds[code] = ind

    await session.commit()
    return {
        "axes": len(existing_axes),
        "ods": len(existing_ods),
        "indicators": len(existing_inds),
    }


async def seed_para_municipalities(session: AsyncSession) -> int:
    mun_path = SEED_DATA_DIR / "para_municipalities.json"
    if not mun_path.exists():
        raise FileNotFoundError(
            f"Arquivo de municípios não encontrado em {mun_path}. "
            "Execute o download dos dados do IBGE antes de rodar o seed."
        )

    raw_items = json.loads(mun_path.read_text(encoding="utf-8-sig"))
    geo_map = _load_ibge_geojson_map()
    existing = {
        m.codigo_ibge: m for m in (await session.execute(select(Municipality))).scalars().all()
    }

    inserted_or_updated = 0
    for idx, item in enumerate(raw_items):
        cod = str(item["id"])
        nome = str(item["nome"])
        micro, meso = _extract_hierarchy(item)
        regiao_int = MICRORREGIAO_TO_REGIAO_INTEGRACAO.get(micro, meso)
        pop, idhm, pib = _deterministic_stats(cod)
        porte = classify_porte_estrato(pop)
        area = _estimate_area(cod, pop)
        dens = Decimal(f"{(pop / float(area)):.2f}") if float(area) > 0 else Decimal("0.00")
        transf = Decimal(f"{round(1900.0 + math.sqrt(max(1.0, 50000.0 / pop)) * 950.0, 2):.2f}")
        receitas_proprias = Decimal(f"{round(min(38.0, 4.5 + (idhm - 0.45) * 85.0), 2):.2f}")
        geom = geo_map.get(cod) or _fallback_bbox_geometry(idx)

        if cod in existing:
            m = existing[cod]
            if m.geom_geojson is None and geom is not None:
                m.geom_geojson = geom
        else:
            m = Municipality(
                codigo_ibge=cod,
                nome=nome,
                nome_normalizado=normalize_text(nome),
                uf="PA",
                microrregiao=micro,
                mesorregiao=meso,
                regiao_integracao=regiao_int,
                populacao=pop,
                porte_estrato=porte,
                area_km2=area,
                densidade_demografica=dens,
                idhm=Decimal(f"{idhm:.3f}"),
                pib_per_capita=Decimal(f"{pib:.2f}"),
                transferencias_per_capita=transf,
                pct_receitas_proprias=receitas_proprias,
                geom_geojson=geom,
            )
            session.add(m)
            existing[cod] = m
        inserted_or_updated += 1

    await session.commit()
    return inserted_or_updated
