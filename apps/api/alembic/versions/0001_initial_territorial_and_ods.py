"""Initial territorial (144 PA municipalities) and 18 ODS catalog schema."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0001_initial_territorial_and_ods"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "thematic_axes",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("slug", sa.String(length=30), nullable=False),
        sa.Column("nome", sa.String(length=60), nullable=False),
        sa.Column("descricao", sa.Text(), nullable=False),
        sa.Column("cor_hex", sa.String(length=7), nullable=False),
        sa.Column("fundamento_legal", sa.Text(), nullable=False),
        sa.Column("impacto_fiscal", sa.Text(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("slug"),
    )
    op.create_index("ix_thematic_axes_slug", "thematic_axes", ["slug"], unique=True)

    op.create_table(
        "ods_goals",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("numero", sa.Integer(), nullable=False),
        sa.Column("titulo", sa.String(length=150), nullable=False),
        sa.Column("descricao", sa.Text(), nullable=False),
        sa.Column("cor_hex", sa.String(length=7), nullable=False),
        sa.Column("is_nacional", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("eixo_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["eixo_id"], ["thematic_axes.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("numero"),
    )
    op.create_index("ix_ods_goals_numero", "ods_goals", ["numero"], unique=True)
    op.create_index("ix_ods_goals_eixo_id", "ods_goals", ["eixo_id"], unique=False)

    op.create_table(
        "indicators",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("codigo_indicador", sa.String(length=50), nullable=False),
        sa.Column("ods_id", sa.Integer(), nullable=False),
        sa.Column("eixo_id", sa.Integer(), nullable=False),
        sa.Column("nome", sa.String(length=255), nullable=False),
        sa.Column("descricao", sa.Text(), nullable=True),
        sa.Column("fonte_oficial_primaria", sa.String(length=150), nullable=False),
        sa.Column("documento_alvo_rag", sa.String(length=255), nullable=True),
        sa.Column("unidade", sa.String(length=80), nullable=False),
        sa.Column("polaridade", sa.String(length=15), nullable=False),
        sa.Column("obrigatoriedade", sa.String(length=30), nullable=False),
        sa.Column("regra_verificacao_a4", sa.JSON(), nullable=True),
        sa.Column("versao", sa.String(length=20), nullable=False),
        sa.Column("is_piloto", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.ForeignKeyConstraint(["eixo_id"], ["thematic_axes.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["ods_id"], ["ods_goals.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("codigo_indicador"),
    )
    op.create_index("ix_indicators_codigo", "indicators", ["codigo_indicador"], unique=True)
    op.create_index("ix_indicators_ods_id", "indicators", ["ods_id"], unique=False)
    op.create_index("ix_indicators_eixo_id", "indicators", ["eixo_id"], unique=False)
    op.create_index("ix_indicators_is_piloto", "indicators", ["is_piloto"], unique=False)

    op.create_table(
        "municipalities",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("codigo_ibge", sa.String(length=7), nullable=False),
        sa.Column("nome", sa.String(length=150), nullable=False),
        sa.Column("nome_normalizado", sa.String(length=150), nullable=False),
        sa.Column("uf", sa.String(length=2), nullable=False),
        sa.Column("microrregiao", sa.String(length=100), nullable=False),
        sa.Column("mesorregiao", sa.String(length=100), nullable=False),
        sa.Column("regiao_integracao", sa.String(length=100), nullable=False),
        sa.Column("populacao", sa.Integer(), nullable=False),
        sa.Column("porte_estrato", sa.String(length=20), nullable=False),
        sa.Column("area_km2", sa.Numeric(precision=12, scale=2), nullable=True),
        sa.Column("densidade_demografica", sa.Numeric(precision=10, scale=2), nullable=True),
        sa.Column("idhm", sa.Numeric(precision=4, scale=3), nullable=True),
        sa.Column("pib_per_capita", sa.Numeric(precision=14, scale=2), nullable=True),
        sa.Column("transferencias_per_capita", sa.Numeric(precision=14, scale=2), nullable=True),
        sa.Column("pct_receitas_proprias", sa.Numeric(precision=6, scale=2), nullable=True),
        sa.Column("geom_geojson", sa.JSON(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("codigo_ibge"),
    )
    op.create_index("ix_municipalities_codigo_ibge", "municipalities", ["codigo_ibge"], unique=True)
    op.create_index("ix_municipalities_nome", "municipalities", ["nome"], unique=False)
    op.create_index(
        "ix_municipalities_nome_normalizado",
        "municipalities",
        ["nome_normalizado"],
        unique=False,
    )
    op.create_index(
        "ix_municipalities_regiao_integracao",
        "municipalities",
        ["regiao_integracao"],
        unique=False,
    )
    op.create_index(
        "ix_municipalities_porte_estrato", "municipalities", ["porte_estrato"], unique=False
    )

    # Em PostgreSQL com PostGIS habilitado, adiciona coluna geom MultiPolygon(4326) e índice GiST.
    if op.get_bind().dialect.name == "postgresql":
        op.execute("CREATE EXTENSION IF NOT EXISTS postgis;")
        op.execute(
            "ALTER TABLE municipalities ADD COLUMN IF NOT EXISTS geom geometry(MultiPolygon, 4326);"
        )
        op.execute(
            "CREATE INDEX IF NOT EXISTS ix_municipalities_geom_gist "
            "ON municipalities USING GIST (geom);"
        )


def downgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute("DROP INDEX IF EXISTS ix_municipalities_geom_gist;")
    op.drop_table("municipalities")
    op.drop_table("indicators")
    op.drop_table("ods_goals")
    op.drop_table("thematic_axes")
