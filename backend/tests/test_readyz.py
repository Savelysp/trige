from fastapi.testclient import TestClient

from app.main import app


def test_readyz_returns_ok() -> None:
    with TestClient(app) as client:
        response = client.get("/readyz")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
