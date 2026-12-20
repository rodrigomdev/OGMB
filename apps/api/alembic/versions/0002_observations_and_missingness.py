"""Indicator observations and official ingestion audit logs."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002_observations_and_missingness"
down_revision: str | None = "0001_initial_territorial_and_ods"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "indicator_observations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("municipio_id", sa.Uuid(), nullable=False),
        sa.Column("indicator_id", sa.Uuid(), nullable=False),
        sa.Column("ano", sa.SmallInteger(), nullable=False),
        sa.Column("valor_numerico", sa.Numeric(precision=16, scale=4), nullable=True),
        sa.Column("origem", sa.String(length=30), nullable=False),
        sa.Column("disponibilidade_oficial", sa.String(length=40), nullable=False),
        sa.Column("status_publicacao", sa.String(length=30), nullable=False),
        sa.Column("intervalo_inf", sa.Numeric(precision=16, scale=4), nullable=True),
        sa.Column("intervalo_sup", sa.Numeric(precision=16, scale=4), nullable=True),
        sa.Column(
            "nivel_confianca_alpha",
            sa.Numeric(precision=4, scale=3),
            nullable=False,
            server_default="0.100",
        ),
        sa.Column("prob_calibrada", sa.Numeric(precision=5, scale=4), nullable=True),
        sa.Column("sinais_verificacao", sa.JSON(), nullable=True),
        sa.Column("fonte_detalhe", sa.String(length=255), nullable=True),
        sa.Column("modelo_versao", sa.String(length=50), nullable=True),
        sa.Column("prompt_versao", sa.String(length=50), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["indicator_id"], ["indicators.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["municipio_id"], ["municipalities.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "municipio_id",
            "indicator_id",
            "ano",
            "origem",
            name="uq_observation_municipio_indicator_ano_origem",
        ),
    )
    op.create_index(
        "ix_indicator_observations_municipio_id",
        "indicator_observations",
        ["municipio_id"],
        unique=False,
    )
    op.create_index(
        "ix_indicator_observations_indicator_id",
        "indicator_observations",
        ["indicator_id"],
        unique=False,
    )
    op.create_index(
        "ix_indicator_observations_ano", "indicator_observations", ["ano"], unique=False
    )
    op.create_index(
        "ix_indicator_observations_origem",
        "indicator_observations",
        ["origem"],
        unique=False,
    )
    op.create_index(
        "ix_indicator_observations_disponibilidade_oficial",
        "indicator_observations",
        ["disponibilidade_oficial"],
        unique=False,
    )

    op.create_table(
        "ingestion_audit_logs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("conector", sa.String(length=60), nullable=False),
        sa.Column("endpoint_url", sa.String(length=512), nullable=False),
        sa.Column("http_status", sa.Integer(), nullable=True),
        sa.Column("payload_md5", sa.String(length=32), nullable=True),
        sa.Column("registros_processados", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("registros_ausentes", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("detalhes", sa.JSON(), nullable=True),
        sa.Column("executed_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_ingestion_audit_logs_conector",
        "ingestion_audit_logs",
        ["conector"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_table("ingestion_audit_logs")
    op.drop_table("indicator_observations")
