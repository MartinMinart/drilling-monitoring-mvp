"""Smoke-тесты Этапа 0: сервис живёт и отвечает."""
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_ok() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "version" in data
    assert data["background"] == {"retention": "stopped", "simulator": "stopped"}


def test_index_returns_html() -> None:
    response = client.get("/")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "Цифровая буровая" in response.text


def test_dashboard_renders(client, seed_minimal) -> None:
    """Дашборд Этапа 5 рендерится (нужна тестовая БД, не data/demo.db)."""
    response = client.get("/dashboard")
    assert response.status_code == 200
    assert "Дашборд" in response.text
