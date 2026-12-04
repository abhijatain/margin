"""GET /api/health (US-708: health check for deploys and monitoring)."""

from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.main import create_app
from tests.helpers import make_settings


def test_health_is_ok_without_login(client: TestClient) -> None:
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "version": "test-sha",
        "checks": {"postgres": "ok"},
    }


def test_health_reports_each_check(app: FastAPI, client: TestClient) -> None:
    async def passing() -> bool:
        return True

    app.state.health_checks["redis"] = passing

    assert client.get("/api/health").json()["checks"] == {"postgres": "ok", "redis": "ok"}


def test_health_is_503_when_any_check_fails(app: FastAPI, client: TestClient) -> None:
    async def failing() -> bool:
        return False

    app.state.health_checks["redis"] = failing

    response = client.get("/api/health")

    # 503 tells the deploy script and load balancer not to send traffic here.
    assert response.status_code == 503
    assert response.json()["status"] == "unavailable"
    assert response.json()["checks"] == {"postgres": "ok", "redis": "failing"}


def test_health_is_503_when_postgres_is_unreachable() -> None:
    # Port 1 on localhost: nothing listens there, so the connection is refused at once.
    unreachable = make_settings(
        database_url=SecretStr("postgresql+psycopg://margin:margin@localhost:1/margin_test")
    )

    with TestClient(create_app(unreachable)) as client:
        response = client.get("/api/health")

    assert response.status_code == 503
    assert response.json()["checks"] == {"postgres": "failing"}
    assert "localhost:1" not in response.text  # never leak connection details
