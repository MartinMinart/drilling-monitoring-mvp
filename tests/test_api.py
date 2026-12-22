"""Тесты API (Этап 3): T-A1..T-A12."""
from datetime import datetime, timedelta, timezone

from app.config import get_settings

API_HEADERS = {"X-API-Key": get_settings().api_key}


def _create_measurement(client, **overrides):
    payload = {
        "equipment_id": 1,
        "parameter": "pressure_discharge",
        "value": 24.0,
        **overrides,
    }
    return client.post("/api/measurements", json=payload, headers=API_HEADERS)


def test_health_ok(client):
    """T-A1: /health отвечает 200."""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_equipment_list(client, seed_minimal):
    """T-A2: список оборудования из seed_minimal (2 насоса)."""
    response = client.get("/api/equipment")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 2
    assert {item["type"] for item in data} == {"mud_pump", "charge_pump"}
    assert data[0]["role"] == "main"
    assert data[1]["role"] == "charge"
    assert data[0]["site"] == "БУ Северная-7"
    assert {
        "id",
        "model",
        "serial_no",
        "install_date",
        "type",
        "role",
        "rig_id",
        "site",
        "status",
    } <= set(data[0])
    assert data[0]["status"] == "unknown"


def test_equipment_detail_and_404(client, seed_minimal):
    """T-A3: /api/equipment/{id} → 200, неизвестный id → 404."""
    ok = client.get("/api/equipment/1")
    assert ok.status_code == 200
    assert ok.json()["id"] == 1

    missing = client.get("/api/equipment/999")
    assert missing.status_code == 404


def test_passport(client, seed_minimal):
    """T-A12: паспорт с историей ТО (поле history присутствует)."""
    response = client.get("/api/equipment/1/passport")
    assert response.status_code == 200
    data = response.json()
    assert data["inventory_no"] == "INV-001"
    assert isinstance(data["history"], list)


def test_measurement_requires_api_key(client, seed_minimal):
    """T-A4a: POST /api/measurements без ключа → 401."""
    response = client.post(
        "/api/measurements",
        json={"equipment_id": 1, "parameter": "pressure_discharge", "value": 24.0},
    )
    assert response.status_code == 401


def test_measurement_created_with_api_key(client, seed_minimal):
    """T-A4b: с ключом → 201 и тело ответа по контракту."""
    response = _create_measurement(client)
    assert response.status_code == 201
    data = response.json()
    assert data["equipment_id"] == 1
    assert data["parameter"] == "pressure_discharge"
    assert data["value"] == 24.0
    assert data["measured_at"]
    assert "status" in data


def test_measurement_unknown_parameter_422(client, seed_minimal):
    """T-A5: кириллический параметр → 422."""
    response = _create_measurement(client, parameter="давление")
    assert response.status_code == 422


def test_measurement_future_time_422(client, seed_minimal):
    """T-A9: measured_at в будущем → 422."""
    future = (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat()
    response = _create_measurement(client, measured_at=future)
    assert response.status_code == 422


def test_measurement_unknown_equipment_404(client, seed_minimal):
    """T-A4c: несуществующее оборудование → 404."""
    response = _create_measurement(client, equipment_id=999)
    assert response.status_code == 404


def test_measurements_list_limit_and_order(client, seed_minimal):
    """T-A6: limit соблюдается, сортировка по measured_at asc."""
    for value in (1.0, 2.0, 3.0, 4.0):
        assert _create_measurement(client, value=value).status_code == 201

    response = client.get("/api/equipment/1/measurements?limit=5")
    assert response.status_code == 200
    data = response.json()
    assert len(data) <= 5
    timestamps = [item["measured_at"] for item in data]
    assert timestamps == sorted(timestamps)


def test_equipment_pagination(client, seed_minimal):
    """T-A17: /api/equipment принимает limit/offset, не меняя формат ответа."""
    first = client.get("/api/equipment?limit=1&offset=0")
    second = client.get("/api/equipment?limit=1&offset=1")

    assert first.status_code == 200
    assert second.status_code == 200
    assert len(first.json()) == 1
    assert len(second.json()) == 1
    assert first.json()[0]["id"] != second.json()[0]["id"]


def test_tasks_pagination(client, seed_minimal):
    """T-A18: /api/tasks принимает limit/offset и отдаёт разные страницы."""
    for parameter in ("pressure_discharge", "temperature_bearing", "vibration"):
        created = client.post(
            "/api/tasks",
            json={"equipment_id": 1, "parameter": parameter, "type": "Проверить"},
            headers=API_HEADERS,
        )
        assert created.status_code == 201

    first = client.get("/api/tasks?limit=2&offset=0")
    second = client.get("/api/tasks?limit=2&offset=2")

    assert first.status_code == 200
    assert second.status_code == 200
    assert len(first.json()) == 2
    assert len(second.json()) == 1
    assert {task["id"] for task in first.json()}.isdisjoint(
        {task["id"] for task in second.json()}
    )


def test_task_lifecycle(client, seed_minimal):
    """T-A7: POST задачи → 201, цепочка статусов до closed."""
    created = client.post(
        "/api/tasks",
        json={
            "equipment_id": 1,
            "parameter": "vibration",
            "type": "Проверить вибрацию",
        },
        headers=API_HEADERS,
    )
    assert created.status_code == 201
    task = created.json()
    assert task["status"] == "created"
    assert task["priority"] == "planned"
    task_id = task["id"]

    for next_status in ("assigned", "in_progress", "done", "closed"):
        patched = client.patch(
            f"/api/tasks/{task_id}",
            json={"status": next_status},
            headers=API_HEADERS,
        )
        assert patched.status_code == 200, next_status
        assert patched.json()["status"] == next_status

    final = client.get("/api/tasks").json()
    closed = next(item for item in final if item["id"] == task_id)
    assert closed["closed_at"] is not None
    assert closed["closed_reason"] == "manual"


def test_task_invalid_transition_409(client, seed_minimal):
    """T-A8: created → closed недопустим → 409."""
    created = client.post(
        "/api/tasks",
        json={"equipment_id": 1, "parameter": "pressure_discharge", "type": "Проверить насос"},
        headers=API_HEADERS,
    )
    task_id = created.json()["id"]

    response = client.patch(
        f"/api/tasks/{task_id}",
        json={"status": "closed"},
        headers=API_HEADERS,
    )
    assert response.status_code == 409


def test_task_unknown_status_422(client, seed_minimal):
    """T-A7b: неизвестный код статуса → 422."""
    created = client.post(
        "/api/tasks",
        json={"equipment_id": 1, "parameter": "pressure_discharge", "type": "Проверить насос"},
        headers=API_HEADERS,
    )
    task_id = created.json()["id"]

    response = client.patch(
        f"/api/tasks/{task_id}",
        json={"status": "Создана"},
        headers=API_HEADERS,
    )
    assert response.status_code == 422


def test_dashboard_status(client, seed_minimal):
    """T-A10: светофор — контракт id/model/status/critical_params."""
    response = client.get("/api/dashboard/status")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 2
    for item in data:
        assert set(item) == {"id", "model", "status", "critical_params"}
        assert item["status"] in {"ok", "warn", "crit", "unknown"}
        assert isinstance(item["critical_params"], list)


def test_demo_accident_ok(client, seed_minimal):
    """T-A11a: DEMO_MODE=true → измерение записано, 200."""
    response = client.post("/api/demo/accident", headers=API_HEADERS)
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_demo_accident_disabled_404(client, seed_minimal, monkeypatch):
    """T-A11b: DEMO_MODE=false → 404."""
    monkeypatch.setattr(get_settings(), "demo_mode", False)
    response = client.post("/api/demo/accident", headers=API_HEADERS)
    assert response.status_code == 404


def test_demo_reset(client, db_session):
    """T-A11c: reset очищает задачи и восстанавливает измерения (все статусы ok)."""
    from app.services.seed import seed_if_empty

    seed_if_empty(db_session)
    assert _create_measurement(client, value=29.5).status_code == 201
    assert client.get("/api/tasks").json() != []
    response = client.post("/api/demo/reset", headers=API_HEADERS)
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

    measurements = client.get("/api/equipment/1/measurements").json()
    assert measurements != []
    assert client.get("/api/tasks").json() == []
    statuses = client.get("/api/dashboard/status").json()
    assert [item["status"] for item in statuses] == ["ok"] * 5


def test_datetime_serialized_as_utc_z(client, seed_minimal):
    """T-A13: datetime в ответах сериализуется как UTC с суффиксом Z."""
    measurement = _create_measurement(client).json()
    assert measurement["measured_at"].endswith("Z")

    task = client.post(
        "/api/tasks",
        json={"equipment_id": 1, "parameter": "pressure_discharge", "type": "Проверить"},
        headers=API_HEADERS,
    ).json()
    assert task["created_at"].endswith("Z")


def test_task_comment_can_be_cleared(client, seed_minimal):
    """T-A14: comment=null в PATCH очищает комментарий (а не игнорируется)."""
    task = client.post(
        "/api/tasks",
        json={"equipment_id": 1, "parameter": "pressure_discharge", "type": "Проверить"},
        headers=API_HEADERS,
    ).json()

    filled = client.patch(
        f"/api/tasks/{task['id']}",
        json={"comment": "проверить давление"},
        headers=API_HEADERS,
    )
    assert filled.json()["comment"] == "проверить давление"

    cleared = client.patch(
        f"/api/tasks/{task['id']}",
        json={"comment": None},
        headers=API_HEADERS,
    )
    assert cleared.json()["comment"] is None


def test_openapi_contract_smoke():
    """T-A15: ключевые пути и поля EquipmentOut не пропали из контракта."""
    from app.main import app

    spec = app.openapi()
    paths = spec["paths"]
    expected = {
        "/health",
        "/api/equipment",
        "/api/equipment/{equipment_id}",
        "/api/equipment/{equipment_id}/passport",
        "/api/equipment/{equipment_id}/measurements",
        "/api/measurements",
        "/api/tasks",
        "/api/tasks/{task_id}",
        "/api/dashboard/status",
        "/api/demo/reset",
        "/api/demo/accident",
    }
    assert expected <= set(paths)
    assert "post" in paths["/api/measurements"]
    assert "patch" in paths["/api/tasks/{task_id}"]
    properties = spec["components"]["schemas"]["EquipmentOut"]["properties"]
    assert "status" in properties
    assert "role" in properties


def test_task_cancel_sets_reason_and_time(client, seed_minimal):
    """T-A16: in_progress → cancelled заполняет closed_at и closed_reason=cancelled."""
    task = client.post(
        "/api/tasks",
        json={"equipment_id": 1, "parameter": "pressure_discharge", "type": "Проверить"},
        headers=API_HEADERS,
    ).json()

    for next_status in ("assigned", "in_progress", "cancelled"):
        response = client.patch(
            f"/api/tasks/{task['id']}",
            json={"status": next_status},
            headers=API_HEADERS,
        )
        assert response.status_code == 200, next_status

    cancelled = response.json()
    assert cancelled["status"] == "cancelled"
    assert cancelled["closed_at"] is not None
    assert cancelled["closed_reason"] == "cancelled"


def test_measurements_history_limit_720(client, db_session):
    """T-A19: limit=720 отдаёт месяц почасовой истории с сортировкой по времени."""
    from app.services.seed import seed_if_empty, seed_measurements_history_if_empty

    seed_if_empty(db_session)
    assert seed_measurements_history_if_empty(db_session) == 30960

    response = client.get("/api/equipment/1/measurements?limit=720")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 720
    timestamps = [item["measured_at"] for item in data]
    assert timestamps == sorted(timestamps)
