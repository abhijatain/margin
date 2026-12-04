"""GET /api/health (US-708: health check for deploys and monitoring)."""

from fastapi import FastAPI
from fastapi.testclient import TestClient


def test_health_is_ok_without_login(client: TestClient) -> None:
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "version": "test-sha", "checks": {}}


def test_health_reports_each_check(app: FastAPI, client: TestClient) -> None:
    async def passing() -> bool:
        return True

    app.state.health_checks["postgres"] = passing

    assert client.get("/api/health").json()["checks"] == {"postgres": "ok"}


def test_health_is_503_when_any_check_fails(app: FastAPI, client: TestClient) -> None:
    async def passing() -> bool:
        return True

    async def failing() -> bool:
        return False

    app.state.health_checks["postgres"] = passing
    app.state.health_checks["redis"] = failing

    response = client.get("/api/health")

    # 503 tells the deploy script and load balancer not to send traffic here.
    assert response.status_code == 503
    assert response.json()["status"] == "unavailable"
    assert response.json()["checks"] == {"postgres": "ok", "redis": "failing"}
