from __future__ import annotations

from unittest.mock import AsyncMock, patch

from httpx import AsyncClient


async def test_root_endpoint(api_client: AsyncClient) -> None:
    response = await api_client.get("/")
    assert response.status_code == 200
    body = response.json()
    assert body["app"] == "OGMB Core Engine"
    assert body["status"] == "active"


async def test_health_live(api_client: AsyncClient) -> None:
    response = await api_client.get("/api/v1/health/live")
    assert response.status_code == 200
    assert response.json() == {"status": "alive"}


async def test_health_ready_ok_when_dependencies_up(api_client: AsyncClient) -> None:
    with (
        patch("ogmb.api.v1.endpoints.health._check_redis", new=AsyncMock(return_value=True)),
        patch("ogmb.api.v1.endpoints.health._check_minio", new=AsyncMock(return_value=True)),
    ):
        response = await api_client.get("/api/v1/health/ready")
    assert response.status_code == 200
    assert response.json() == {
        "database": True,
        "redis": True,
        "minio": True,
        "overall": True,
    }


async def test_health_ready_503_when_dependency_down(api_client: AsyncClient) -> None:
    with (
        patch("ogmb.api.v1.endpoints.health._check_redis", new=AsyncMock(return_value=False)),
        patch("ogmb.api.v1.endpoints.health._check_minio", new=AsyncMock(return_value=True)),
    ):
        response = await api_client.get("/api/v1/health/ready")
    assert response.status_code == 503
    body = response.json()
    assert body["database"] is True
    assert body["redis"] is False
    assert body["overall"] is False
