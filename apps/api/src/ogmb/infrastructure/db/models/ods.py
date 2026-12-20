from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import JSON, Boolean, ForeignKey, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ogmb.core.database import Base


class ThematicAxis(Base):
    __tablename__ = "thematic_axes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    slug: Mapped[str] = mapped_column(String(30), unique=True, index=True, nullable=False)
    nome: Mapped[str] = mapped_column(String(60), nullable=False)
    descricao: Mapped[str] = mapped_column(Text, nullable=False)
    cor_hex: Mapped[str] = mapped_column(String(7), nullable=False)
    fundamento_legal: Mapped[str] = mapped_column(Text, nullable=False)
    impacto_fiscal: Mapped[str] = mapped_column(Text, nullable=False)

    ods_goals = relationship("OdsGoal", back_populates="eixo", order_by="OdsGoal.numero")
    indicators = relationship("Indicator", back_populates="eixo")


class OdsGoal(Base):
    __tablename__ = "ods_goals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    numero: Mapped[int] = mapped_column(Integer, unique=True, index=True, nullable=False)
    titulo: Mapped[str] = mapped_column(String(150), nullable=False)
    descricao: Mapped[str] = mapped_column(Text, nullable=False)
    cor_hex: Mapped[str] = mapped_column(String(7), nullable=False)
    is_nacional: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    eixo_id: Mapped[int] = mapped_column(
        ForeignKey("thematic_axes.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )

    eixo = relationship("ThematicAxis", back_populates="ods_goals")
    indicators = relationship("Indicator", back_populates="ods")


class Indicator(Base):
    __tablename__ = "indicators"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    codigo_indicador: Mapped[str] = mapped_column(
        String(50), unique=True, index=True, nullable=False
    )
    ods_id: Mapped[int] = mapped_column(
        ForeignKey("ods_goals.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    eixo_id: Mapped[int] = mapped_column(
        ForeignKey("thematic_axes.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    nome: Mapped[str] = mapped_column(String(255), nullable=False)
    descricao: Mapped[str | None] = mapped_column(Text, nullable=True)
    fonte_oficial_primaria: Mapped[str] = mapped_column(String(150), nullable=False)
    documento_alvo_rag: Mapped[str | None] = mapped_column(String(255), nullable=True)
    unidade: Mapped[str] = mapped_column(String(80), nullable=False)
    polaridade: Mapped[str] = mapped_column(String(15), nullable=False)  # positiva | negativa
    obrigatoriedade: Mapped[str] = mapped_column(
        String(30), default="obrigatorio", nullable=False
    )  # obrigatorio | fiscal_critico | recomendado
    regra_verificacao_a4: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    versao: Mapped[str] = mapped_column(String(20), default="1.0", nullable=False)
    is_piloto: Mapped[bool] = mapped_column(Boolean, default=False, index=True, nullable=False)

    ods = relationship("OdsGoal", back_populates="indicators")
    eixo = relationship("ThematicAxis", back_populates="indicators")
    observations = relationship(
        "IndicatorObservation",
        back_populates="indicator",
        cascade="all, delete-orphan",
    )
