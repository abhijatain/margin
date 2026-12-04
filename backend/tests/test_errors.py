"""Every error, expected or not, uses the same response format."""

from fastapi import APIRouter, FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel

from app.core.errors import AppError


class Item(BaseModel):
    name: str
    quantity: int


def _add_test_routes(app: FastAPI) -> None:
    """Routes that exist only in these tests, to trigger each kind of error."""
    router = APIRouter()

    @router.get("/raises-app-error")
    async def raises_app_error() -> None:
        raise AppError(
            "file_too_large",
            "Files must be under 10 MB.",
            status_code=413,
            details={"limit_mb": 10},
        )

    @router.get("/crashes")
    async def crashes() -> None:
        raise RuntimeError("secret database password is hunter2")

    @router.post("/items")
    async def create_item(item: Item) -> Item:
        return item

    app.include_router(router, prefix="/api/test")


def test_app_error_uses_its_code_and_status(app: FastAPI, client: TestClient) -> None:
    _add_test_routes(app)

    response = client.get("/api/test/raises-app-error")

    assert response.status_code == 413
    assert response.json() == {
        "error": {
            "code": "file_too_large",
            "message": "Files must be under 10 MB.",
            "details": {"limit_mb": 10},
        }
    }


def test_unknown_url_is_404_in_standard_format(client: TestClient) -> None:
    response = client.get("/api/does-not-exist")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


def test_wrong_method_is_405_in_standard_format(client: TestClient) -> None:
    response = client.post("/api/health")

    assert response.status_code == 405
    assert response.json()["error"]["code"] == "method_not_allowed"


def test_invalid_body_lists_each_problem_without_echoing_input(
    app: FastAPI, client: TestClient
) -> None:
    _add_test_routes(app)

    response = client.post("/api/test/items", json={"name": "Rice", "quantity": "lots"})

    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "validation_error"
    assert error["details"]["fields"] == [
        {
            "location": ["body", "quantity"],
            "problem": "Input should be a valid integer, unable to parse string as an integer",
        }
    ]
    assert "lots" not in response.text  # submitted values are not echoed back


def test_unexpected_error_is_500_and_hides_details(app: FastAPI, client: TestClient) -> None:
    _add_test_routes(app)

    response = client.get("/api/test/crashes")

    assert response.status_code == 500
    assert response.json()["error"]["code"] == "internal_error"
    assert "hunter2" not in response.text  # internal details never reach the client
    assert "x-request-id" in response.headers  # so the user can report it
