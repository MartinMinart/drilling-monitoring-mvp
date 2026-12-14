# Сценарии тестирования

## 1. Автоматические тесты (pytest)

### 1.1. Модели (`tests/test_models.py`)
- T-M1. Создание `Equipment` + `DigitalPassport` (связь 1:1).
- T-M2. Связь `Equipment` → `Measurement` (1:много), индекс по `(equipment_id, measured_at)`.
- T-M3. `Regulation` хранит 4 порога и `unit`.
- T-M4. `MaintenanceTask`: допустимые статусы, `closed_at` заполняется при закрытии.

### 1.2. API (`tests/test_api.py`)
- T-A1. `GET /health` → 200, `status=ok`.
- T-A2. `GET /api/equipment` → 200, список.
- T-A3. `GET /api/equipment/{id}` → 200; неизвестный id → 404.
- T-A4. `POST /api/measurements` без ключа → 401; с ключом → 201.
- T-A5. `POST /api/measurements` с параметром `"давление"` (кириллица) → 422.
- T-A6. `GET /api/equipment/{id}/measurements?limit=5` → ≤ 5 точек, сортировка по времени.
- T-A7. `PATCH /api/tasks/{id}` переход «Создана → Назначена → В работе → Выполнена → Закрыта».
- T-A8. `PATCH` закрыть неназначенную задачу → 400/409.

### 1.3. Мониторинг (`tests/test_monitoring.py`)

- T-MON1. `warn` → создаётся задача `planned`; повторный `warn` — дубля нет.
- T-MON2. `warn` → `crit`: существующая задача эскалируется до `urgent`, дубля нет.
- T-MON3. `crit` → `ok` × K подряд → задача `closed`, `closed_reason="auto_ok"`.
- T-MON4. Гистерезис: чередование `ok`/`warn` (меньше K подряд `ok`) не закрывает задачу.
- T-MON5. Нет измерений дольше `STALE_SECONDS` → статус оборудования `unknown`.
- T-MON6. Невалидный переход статуса задачи → `409`; неизвестный параметр → `422`;
  POST без ключа → `401`.

### 1.4. Симулятор (`tests/test_simulator.py`)
- T-SIM1. Один шаг симулятора создаёт измерение и меняет статус.
- T-SIM2. `POST /api/demo/reset` очищает измерения и задачи.
- T-SIM3. `POST /api/demo/accident` создаёт `crit`-измерение и задачу.

**Фикстуры (`tests/conftest.py`):** in-memory SQLite (`StaticPool`), `dependency_overrides[get_db]`,
сид минимального набора (2 насоса, 4 регламента).

---

## 2. Ручные сценарии (UAT)

### UAT-01. Светофор и автообновление
1. Открыть `/dashboard`.
2. Убедиться: все насосы зелёные.
3. Запустить `DEMO_MODE` (или `POST /api/demo/accident`).
4. В течение 5–10 сек цвет меняется на жёлтый/красный без перезагрузки.

### UAT-02. Дедупликация задач
1. `POST /api/measurements` с `value=crit` три раза подряд.
2. `GET /api/tasks` → одна открытая задача по этой паре.

### UAT-03. Автозакрытие
1. После аварии отправить измерение в норме.
2. `GET /api/tasks` → задача закрыта, `closed_at` заполнен.

### UAT-04. Паспорт и руководство
1. Открыть `/equipment/1`.
2. Нажать «Скачать руководство» → скачивается PDF-заглушка.
3. История ремонтов отображается.

### UAT-05. Сброс демо
1. Нажать «Сбросить демо».
2. Все статусы зелёные, активных задач нет.

---

## 3. Проверки перед коммитом
- `ruff check .` → без ошибок.
- `pytest -v` → все зелёные.
- `uvicorn app.main:app --reload` → `/health`, `/docs`, `/dashboard` отвечают.
