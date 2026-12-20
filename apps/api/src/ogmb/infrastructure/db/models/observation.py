from __future__ import annotations

import uuid
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    JSON,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    SmallInteger,
    String,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ogmb.core.database import Base


class IndicatorObservation(Base):
    __tablename__ = "indicator_observations"
    __table_args__ = (
        UniqueConstraint(
            "municipio_id",
            "indicator_id",
            "ano",
            "origem",
            name="uq_observation_municipio_indicator_ano_origem",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    municipio_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("municipalities.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    indicator_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("indicators.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    ano: Mapped[int] = mapped_column(SmallInteger, index=True, nullable=False)
    valor_numerico: Mapped[Decimal | None] = mapped_column(Numeric(16, 4), nullable=True)

    # Honestidade Epistemológica: OFICIAL | RAG_RECUPERADO | ESTIMADO | SEM_DADO
    origem: Mapped[str] = mapped_column(String(30), index=True, nullable=False)
    # RF07: PRESENTE | AUSENTE_NAO_DIVULGADO | AUSENTE_SIGILO_ESTATISTICO | AUSENTE_SEM_COLETA
    disponibilidade_oficial: Mapped[str] = mapped_column(String(40), index=True, nullable=False)
    # Governança: PUBLICADO | EM_REVISAO | REJEITADO
    status_publicacao: Mapped[str] = mapped_column(String(30), default="PUBLICADO", nullable=False)

    # Predição Conforme & Calibração
    intervalo_inf: Mapped[Decimal | None] = mapped_column(Numeric(16, 4), nullable=True)
    intervalo_sup: Mapped[Decimal | None] = mapped_column(Numeric(16, 4), nullable=True)
    nivel_confianca_alpha: Mapped[Decimal] = mapped_column(
        Numeric(4, 3), default=Decimal("0.100"), nullable=False
    )
    prob_calibrada: Mapped[Decimal | None] = mapped_column(Numeric(5, 4), nullable=True)
    sinais_verificacao: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)

    fonte_detalhe: Mapped[str | None] = mapped_column(String(255), nullable=True)
    modelo_versao: Mapped[str | None] = mapped_column(String(50), nullable=True)
    prompt_versao: Mapped[str | None] = mapped_column(String(50), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )

    municipio = relationship("Municipality", back_populates="observations")
    indicator = relationship("Indicator", back_populates="observations")


class IngestionAuditLog(Base):
    __tablename__ = "ingestion_audit_logs"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    conector: Mapped[str] = mapped_column(String(60), index=True, nullable=False)
    endpoint_url: Mapped[str] = mapped_column(String(512), nullable=False)
    http_status: Mapped[int | None] = mapped_column(Integer, nullable=True)
    payload_md5: Mapped[str | None] = mapped_column(String(32), nullable=True)
    registros_processados: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    registros_ausentes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False)  # SUCESSO | ERRO
    detalhes: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    executed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )
