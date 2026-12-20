from __future__ import annotations

import uuid
from decimal import Decimal
from typing import Any

from sqlalchemy import JSON, Integer, Numeric, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ogmb.core.database import Base


class Municipality(Base):
    __tablename__ = "municipalities"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    codigo_ibge: Mapped[str] = mapped_column(String(7), unique=True, index=True, nullable=False)
    nome: Mapped[str] = mapped_column(String(150), index=True, nullable=False)
    nome_normalizado: Mapped[str] = mapped_column(String(150), index=True, nullable=False)
    uf: Mapped[str] = mapped_column(String(2), default="PA", nullable=False)
    microrregiao: Mapped[str] = mapped_column(String(100), nullable=False)
    mesorregiao: Mapped[str] = mapped_column(String(100), nullable=False)
    regiao_integracao: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    populacao: Mapped[int] = mapped_column(Integer, nullable=False)
    porte_estrato: Mapped[str] = mapped_column(String(20), index=True, nullable=False)
    area_km2: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)
    densidade_demografica: Mapped[Decimal | None] = mapped_column(Numeric(10, 2), nullable=True)
    idhm: Mapped[Decimal | None] = mapped_column(Numeric(4, 3), nullable=True)
    pib_per_capita: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    transferencias_per_capita: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    pct_receitas_proprias: Mapped[Decimal | None] = mapped_column(Numeric(6, 2), nullable=True)
    geom_geojson: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)

    observations = relationship(
        "IndicatorObservation",
        back_populates="municipio",
        cascade="all, delete-orphan",
    )
