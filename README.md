# Observatório Geral dos Municípios Brasileiros (OGMB)

Plataforma open-source (MIT) de transparência pública e monitoramento dos **18 Objetivos de Desenvolvimento Sustentável (ODS)** — incluindo o **ODS 18 Nacional de Igualdade Étnico-Racial** — nos **144 municípios do Estado do Pará**, guiada pelo princípio da **Honestidade Epistemológica**.

## Princípio da Honestidade Epistemológica

Todo indicador exibido pelo OGMB é segregado explicitamente por sua linhagem:

- **OFICIAL** (Verde Escuro `#065F46`): coletado diretamente de bases oficiais (IBGE, INEP, DATASUS, SNIS/SINISA, TSE).
- **RAG_RECUPERADO** (Azul Petróleo `#0E7490`): extraído de documentos municipais via RAG e validado por verificação determinística A4.
- **ESTIMADO** (Âmbar `#B45309`): imputado por modelos estatísticos/ML acompanhados de intervalo de incerteza calibrado (*Conformal Prediction*).
- **SEM_DADO** (Cinza Neutro `#64748B`): lacuna explícita mantida quando não há evidência confiável.

## Estrutura do Monorepo

```text
OGMB/
├── apps/
│   ├── api/                 # Backend FastAPI (Clean Architecture + SQLAlchemy 2 Async + Alembic + Celery)
│   └── web/                 # Frontend Angular Standalone + Signals + Tailwind CSS + Leaflet
├── infra/
│   └── docker/
│       └── postgres/        # Dockerfile postgis/postgis:16-3.4 + pgvector + init-extensions.sql
├── .github/workflows/ci.yml # CI (Ruff, Pytest, Angular Build)
├── docker-compose.yml       # PostgreSQL/PostGIS/pgvector, Redis, MinIO (+ perfil full com API/Worker)
├── .env.example
└── LICENSE                  # MIT
```

## Status das Fatias Implementadas

- **Fatia 0**: Fundação monorepo, Docker Compose (PostGIS + pgvector + Redis + MinIO), CI, FastAPI base com healthchecks (`/api/v1/health/live`, `/api/v1/health/ready`) e shell Angular Standalone.
- **Fatia 1**: Malha territorial dos **144 municípios do Pará** (estratificação de porte `pequeno` / `medio` / `grande`, regiões de integração e GeoJSON), **4 Eixos Temáticos**, **18 ODS** e **8 Indicadores Piloto** (`IND_01` a `IND_08`).
- **Fatia 2**: Conectores oficiais modulares (IBGE, INEP, DATASUS, SNIS, TSE) com retry/backoff e auditoria MD5, Celery/Redis Beat, motor de diagnóstico de lacunas e Perfil Municipal v1 com Matriz de Calor de Lacunas.

## Bootstrap Local

### 1. Infraestrutura via Docker (ou WSL)
```bash
cp .env.example .env
docker compose up -d
```

### 2. Backend FastAPI (`uv`)
```bash
cd apps/api
uv sync --dev
uv run alembic upgrade head
uv run python -m ogmb.infrastructure.seeds.run_seeds
uv run uvicorn ogmb.main:app --reload --port 8000
```

- Swagger OpenAPI: `http://localhost:8000/docs`
- Redoc: `http://localhost:8000/redoc`
- Readiness: `http://localhost:8000/api/v1/health/ready`

### 3. Frontend Angular (`pnpm`)
```bash
cd apps/web
pnpm install
pnpm start
```

- Portal: `http://localhost:4200`

### 4. Verificação e Testes
```bash
# Backend
uv run --directory apps/api ruff check .
uv run --directory apps/api ruff format --check .
uv run --directory apps/api pytest -v

# Frontend
pnpm --dir apps/web build
```

## Licença

MIT License — consulte [LICENSE](LICENSE).
