# CODE_TOUR — что где лежит и почему

Одна страница для собеседования/ревью: как устроен проект и что объяснять.

## Как читать проект за 10 минут

1. `docs/INITIATIVE_CARD.md` и `docs/BRD.md` — зачем нужен пилот и какие бизнес-цели.
2. `docs/SPEC.md` — ФТТ, модель данных и контракты API.
3. `docs/API.md` — эндпоинты, коды ошибок, примеры запросов.
4. `app/services/monitoring.py` — ядро домена: пороги, дедупликация, эскалация,
   автозакрытие, статус светофора.
5. `app/web/dashboard.py` и `app/templates/` — как домен показывается оператору
   (HTMX-фрагменты, Chart.js, светлая/тёмная темы).
6. `tests/` — исполняемая спецификация: T-MON, T-A, T-W, T-SIM, T-RET, T-P, T-LIFE.
7. `app/services/process_analytics.py` — process mining по журналу событий.

## Структура

- `app/main.py` — точка входа FastAPI: `/health` (версия, `demo_mode`, статусы
  фоновых задач `background`), `/`, подключение API и web-роутеров, `lifespan`:
  `create_all`, автосед, закрытие устаревших задач, retention, фоновые задачи
  `retention_loop` (всегда) и `simulator_loop` (при `DEMO_MODE=true`).
- `app/config.py` — настройки из `.env` (pydantic-settings): БД, пороги, интервалы
  фоновых задач, `open_overdue_minutes`.
- `app/database.py` — engine, `SessionLocal`, `get_db`, SQLite PRAGMA
  (`journal_mode=WAL`, `busy_timeout=5000`).
- `app/models/` — SQLAlchemy 2.0 (`Mapped`, `mapped_column`): `Rig`, `Equipment`,
  `DigitalPassport`, `MaintenanceHistory`, `Measurement` (индексы по паре
  `equipment_id + measured_at` и по `measured_at`), `Regulation` (4 порога + unit),
  `MaintenanceTask`, `TaskEvent`.
- `app/schemas/` — Pydantic v2-схемы API (`from_attributes=True`, сериализация UTC с `Z`).
- `app/api/` — роутеры: `equipment`, `measurements`, `tasks`, `status`, `process`,
  `demo`; `deps.py` — `get_db` и `require_api_key`.
- `app/services/monitoring.py` — `is_critical`, `classify_status`, `find_regulation`,
  `equipment_status`, `check_regulations`, `close_stale_tasks`, `ALLOWED_TRANSITIONS`.
- `app/services/demo.py` — общие демо-действия API и UI: авария, сброс, проверка режима.
- `app/services/simulator.py` — проигрывание `measurements_scenario.json`; шаг пишет
  измерения по всем 5 единицам и их параметрам и прогоняет мониторинг;
  `motor_hours` ведётся по `serial_no` и пишется монотонно раз в N шагов.
- `app/services/retention.py` — удаление измерений старше `RETENTION_HOURS` батчами.
- `app/services/resilience.py` — повторные попытки при `database is locked`.
- `app/services/process_analytics.py` — MTTR, автозакрытия, эскалации, просроченные,
  карта переходов и строки CSV.
- `app/services/seed.py` — идемпотентная загрузка синтетики из `data/synthetic/`.
- `app/services/event_log.py` — запись событий задач.
- `app/web/dashboard.py` — HTML-дашборд, HTMX-фрагменты (`/dashboard/table`,
  `/dashboard/tasks`, `/dashboard/events`, `/dashboard/process`), карточка оборудования.
- `app/web/labels.py` — русские подписи статусов, типов/ролей оборудования и
  13 параметров, канонический `PARAMETER_ORDER` (в API — только коды).
- `app/templates/` — `base`, `dashboard`, `_equipment_table`, `_active_tasks`,
  `_events_log`, `_process_card`, `equipment`, `404`, `placeholder`.
- `app/static/` — `style.css` (CSS-переменные, light/dark), PDF-заглушки руководств
  `pump_unbt950.pdf`, `pump_de250.pdf`, `pump_shn150.pdf`.
- `data/synthetic/` — 5 единиц оборудования, 24 регламента, история ТО, сценарий
  измерений (6 шагов × 43 значения) и история 30 960 точек.
- `scripts/` — `init_db.py` (`--reset`), `simulate_dynamics.py`,
  `generate_history.py`, `generate_manuals.py`.
- `tests/` — `conftest.py` (in-memory SQLite + `StaticPool`, `dependency_overrides`),
  тесты моделей, API, мониторинга, демо, процесса, retention, симулятора, устойчивости
  и lifespan (`tests/test_lifespan.py`: запуск/отмена задач, ошибки циклов, `/health.background`).
- `docker-compose.yml`, `Dockerfile` (healthcheck), `render.yaml` — локальный Docker и Render.
- `.github/workflows/ci.yml` — install → ruff → pytest + coverage → `init_db --reset` →
  docker build + smoke `/health`; `.pre-commit-config.yaml`, `.github/dependabot.yml`.
- `docs/internal/CHECKLIST_STATUS.md` — состояние проекта по чек-листу `docs/internal/CHECKLIST.md`;
  `LICENSE`, `SECURITY.md` — лицензия и политика безопасности.

## Ключевые решения

- **Домен в сервисах, не в моделях.** `is_critical` и `classify_status` живут только
  в `monitoring.py`; модели остаются простыми.
- **Коды в API, подписи в UI.** Параметры — 13 кодов (`pressure_discharge`,
  `pressure_inlet`, `temperature_mud`, `temperature_bearing`, `temperature_reducer`,
  `vibration`, `stroke_rate`, `compensator_pressure`, `lube_pressure`, `level_doliv`,
  `current_motor`, `power_kw`, `motor_hours`), статусы —
  `created/assigned/in_progress/done/closed/cancelled`.
- **Одна открытая задача на пару (equipment_id, parameter).** Повторный `warn` не создаёт
  дубль; `warn→crit` — эскалация; K подряд `ok` — автозакрытие.
- **SQLite как осознанный MVP-выбор.** WAL + `busy_timeout` + ретраи и батчевый retention
  снимают большую часть проблем конкурентной записи; PostgreSQL — фаза 2.
- **Event log как основа process mining.** `task_event` хранит created/escalated/auto_closed
  и ручные переходы; CSV-экспорт работает офлайн, XES/pm4py — фаза 2.
- **Демо-режим управляемый.** Симулятор + кнопки «Авария»/«Сброс», cooldown 10 с,
  UI-маршруты без ключа, API-маршруты — с ключом.
- **Открытые GET by design.** Демо-данные не секретны; изменяющие запросы защищены
  `X-API-Key`. Rate limiting и SSO — фаза 2.

## Что объяснять на собеседовании

- Почему дедупликация и гистерезис реализованы в сервисе, а не в БД.
- Как считается статус оборудования: худший из последних значений параметров,
  `unknown` при устаревании, `warn/crit` по четырём порогам.
- Как устроен `lifespan`: автосед, stale-restart, retention, фоновые задачи и их отмена.
- Почему `asyncio.to_thread` для синхронной SQLAlchemy-сессии и `--workers 1`.
- Как событие задачи попадает в журнал и как из него считаются MTTR и карта переходов.
- Как тесты изолируют БД (`StaticPool`) и почему `TestClient` без lifespan в фикстурах.
