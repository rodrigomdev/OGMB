from __future__ import annotations

from ogmb.infrastructure.connectors.base import (
    BaseConnector,
    FetchedObservation,
    TransientConnectorError,
)
from ogmb.infrastructure.connectors.official_connectors import (
    DatasusConnector,
    IbgeConnector,
    InepConnector,
    SnisConnector,
    TseConnector,
)

__all__ = [
    "BaseConnector",
    "DatasusConnector",
    "FetchedObservation",
    "IbgeConnector",
    "InepConnector",
    "SnisConnector",
    "TransientConnectorError",
    "TseConnector",
]
