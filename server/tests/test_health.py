"""HTTP contract for the API liveness endpoint."""

from fastapi.testclient import TestClient

from app import app


def test_health_returns_ok_without_database_access() -> None:
    # The client skips lifespan so this test exercises liveness without a database.
    client = TestClient(app)

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
