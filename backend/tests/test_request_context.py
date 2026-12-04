"""Request IDs: every response carries one, so problems can be traced in the logs."""

import pytest
from fastapi.testclient import TestClient


def test_new_request_id_is_added_when_none_is_sent(client: TestClient) -> None:
    response = client.get("/api/health")

    request_id = response.headers["x-request-id"]
    assert len(request_id) == 32  # uuid4 hex


def test_incoming_request_id_is_kept(client: TestClient) -> None:
    response = client.get("/api/health", headers={"X-Request-ID": "abc-123_XYZ"})

    assert response.headers["x-request-id"] == "abc-123_XYZ"


@pytest.mark.parametrize(
    "unsafe_id",
    [
        "has spaces",
        "x" * 65,  # too long
        "line\nbreak",
        "<script>",
    ],
)
def test_unsafe_incoming_request_id_is_replaced(client: TestClient, unsafe_id: str) -> None:
    # Untrusted values must not end up in our logs as-is.
    response = client.get("/api/health", headers={"X-Request-ID": unsafe_id})

    assert response.headers["x-request-id"] != unsafe_id
    assert len(response.headers["x-request-id"]) == 32


def test_each_request_gets_a_different_id(client: TestClient) -> None:
    first = client.get("/api/health").headers["x-request-id"]
    second = client.get("/api/health").headers["x-request-id"]

    assert first != second
