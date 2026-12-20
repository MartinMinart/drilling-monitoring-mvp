"""Тесты безопасности (P1 A-02): заголовки, CSRF Origin/Referer для UI-демо."""
import pytest
from sqlalchemy import select

from app.config import get_settings
from app.models import MaintenanceTask, Measurement

API_HEADERS = {"X-API-Key": get_settings().api_key}


@pytest.fixture(autouse=True)
def _reset_demo_state():
    from app.services.simulator import reset_simulator_state
    from app.web import dashboard as web_dashboard

    web_dashboard.reset_demo_cooldown()
    reset_simulator_state()
    yield
    web_dashboard.reset_demo_cooldown()
    reset_simulator_state()


def test_security_headers_on_responses(client, seed_minimal):
    """T-SEC3: security-заголовки есть на API, HTML, /docs и 404."""
    for path in ("/health", "/dashboard", "/docs", "/no-such-page"):
        response = client.get(path)
        headers = response.headers
        assert headers["x-content-type-options"] == "nosniff", path
        assert headers["x-frame-options"] == "DENY", path
        assert headers["referrer-policy"] == "strict-origin-when-cross-origin", path
        assert "camera=()" in headers["permissions-policy"], path
        csp = headers["content-security-policy"]
        assert "default-src 'self'" in csp, path
        assert "frame-ancestors 'none'" in csp, path
        assert "https://cdn.jsdelivr.net" in csp, path


def test_ui_demo_rejects_foreign_origin_without_side_effects(client, db_session, seed_minimal):
    """T-SEC4: чужой Origin → 403, данные не меняются, cooldown не расходуется."""
    response = client.post(
        "/dashboard/demo/accident",
        headers={"Origin": "https://evil.example"},
    )
    assert response.status_code == 403
    assert db_session.scalars(select(Measurement)).all() == []
    assert db_session.scalars(select(MaintenanceTask)).all() == []

    same_origin = client.post(
        "/dashboard/demo/accident",
        headers={"Origin": "http://testserver"},
    )
    assert same_origin.status_code == 200
    assert db_session.scalars(select(Measurement)).all() != []


def test_ui_demo_reset_rejects_foreign_referer(client, db_session, seed_minimal):
    """T-SEC5: чужой Referer → 403 до cooldown, данные и задачи не удаляются."""
    created = client.post(
        "/api/measurements",
        json={"equipment_id": 1, "parameter": "pressure_discharge", "value": 34.0},
        headers=API_HEADERS,
    )
    assert created.status_code == 201
    measurements_before = len(db_session.scalars(select(Measurement)).all())
    tasks_before = len(db_session.scalars(select(MaintenanceTask)).all())
    assert measurements_before > 0 and tasks_before > 0

    rejected = client.post(
        "/dashboard/demo/reset",
        headers={"Referer": "https://evil.example/attack"},
    )
    assert rejected.status_code == 403
    assert len(db_session.scalars(select(Measurement)).all()) == measurements_before
    assert len(db_session.scalars(select(MaintenanceTask)).all()) == tasks_before

    allowed = client.post(
        "/dashboard/demo/reset",
        headers={"Referer": "http://testserver/dashboard"},
    )
    assert allowed.status_code == 200
