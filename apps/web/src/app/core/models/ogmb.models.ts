export type EpistemicOrigin = 'OFICIAL' | 'RAG_RECUPERADO' | 'ESTIMADO' | 'SEM_DADO';

export interface CompletenessSummary {
  total_indicadores: number;
  oficiais: number;
  rag_recuperados: number;
  estimados: number;
  sem_dado: number;
  completude_oficial_pct: number;
  completude_pct: number;
  nivel: 'alto' | 'moderado' | 'em_recuperacao';
  fonte_predominante: EpistemicOrigin;
}

export interface Municipality {
  id: string;
  codigo_ibge: string;
  nome: string;
  uf: string;
  microrregiao: string;
  mesorregiao: string;
  regiao_integracao: string;
  populacao: number;
  porte_estrato: 'pequeno' | 'medio' | 'grande';
  area_km2: number | null;
  densidade_demografica: number | null;
  idhm: number | null;
  pib_per_capita: number | null;
  completude?: CompletenessSummary;
}

export interface MunicipalitiesResponse {
  total: number;
  limit: number;
  offset: number;
  items: Municipality[];
}

export interface OverviewStats {
  ano_referencia: number;
  total_municipios: number;
  total_ods: number;
  pct_oficiais: number;
  pct_rag_recuperados: number;
  pct_estimados: number;
  pct_sem_dado: number;
  por_porte: Array<{
    porte_estrato: string;
    municipios: number;
    pct_oficial: number;
    pct_rag: number;
    pct_estimado: number;
    pct_sem_dado: number;
  }>;
}

export interface HealthReadyResponse {
  database: boolean;
  redis: boolean;
  minio: boolean;
  overall: boolean;
}

export interface IndicatorSummary {
  id: string;
  codigo_indicador: string;
  nome: string;
  unidade: string;
  polaridade: string;
  fonte_oficial_primaria: string;
  is_piloto: boolean;
}

export interface OdsHierarchyItem {
  id: number;
  numero: number;
  titulo: string;
  descricao: string;
  cor_hex: string;
  is_nacional: boolean;
  total_indicadores: number;
  indicadores: IndicatorSummary[];
}

export interface ThematicAxisItem {
  id: number;
  slug: string;
  nome: string;
  descricao: string;
  cor_hex: string;
  fundamento_legal: string;
  impacto_fiscal: string;
  ods: OdsHierarchyItem[];
}

export interface OdsHierarchyResponse {
  total_eixos: number;
  total_ods: number;
  total_indicadores: number;
  eixos: ThematicAxisItem[];
}

export interface DashboardIndicator {
  id: string;
  codigo: string;
  nome: string;
  valor: number | null;
  unidade: string;
  polaridade: string;
  origem: EpistemicOrigin;
  disponibilidade_oficial: string;
  intervalo_conforme: [number, number] | null;
  prob_calibrada: number | null;
  fonte: string;
  modelo_versao: string | null;
  is_piloto: boolean;
}

export interface DashboardResponse {
  municipio: {
    id: string;
    codigo_ibge: string;
    nome: string;
    uf: string;
    microrregiao: string;
    mesorregiao: string;
    regiao_integracao: string;
    populacao: number;
    porte_estrato: string;
    idhm: number | null;
    pib_per_capita: number | null;
  };
  ano_referencia: number;
  grandezas: {
    total_indicadores_catalogo: number;
    oficiais_coletados: number;
    rag_recuperados: number;
    estimados_cientificamente: number;
    abstencoes_declaradas: number;
  };
  eixos: Array<{
    slug: string;
    nome: string;
    cor_hex: string;
    ods: Array<{
      ods_numero: number;
      titulo: string;
      cor_hex: string;
      is_nacional: boolean;
      indicadores: DashboardIndicator[];
    }>;
  }>;
}

export interface GapsResponse {
  municipio: {
    codigo_ibge: string;
    nome: string;
    porte_estrato: string;
    regiao_integracao: string;
  };
  anos: number[];
  matriz: Array<{
    codigo_indicador: string;
    nome: string;
    eixo: string;
    fonte_oficial_primaria: string;
    unidade: string;
    celulas: Array<{
      ano: number;
      origem: EpistemicOrigin;
      disponibilidade_oficial: string;
      valor: number | null;
    }>;
  }>;
  resumo_eixos: Array<{
    eixo: string;
    total_celulas: number;
    oficiais: number;
    rag_recuperados: number;
    estimados: number;
    sem_dado: number;
    taxa_oficial_pct: number;
    taxa_incompletude_oficial_pct: number;
  }>;
}
