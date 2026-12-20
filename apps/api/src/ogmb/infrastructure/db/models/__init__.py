from __future__ import annotations

from ogmb.infrastructure.db.models.municipality import Municipality
from ogmb.infrastructure.db.models.observation import IndicatorObservation, IngestionAuditLog
from ogmb.infrastructure.db.models.ods import Indicator, OdsGoal, ThematicAxis

__all__ = [
    "Indicator",
    "IndicatorObservation",
    "IngestionAuditLog",
    "Municipality",
    "OdsGoal",
    "ThematicAxis",
]
