# PROGRESS — лог этапов

## Этап 0. Skeleton + готовность к Render — 2026-12-14
- Создана структура `drilling-monitoring-mvp`.
- Настроен Python 3.12.10 (`py install 3.12`), venv, зависимости.
- Добавлены `app/main.py`, `config.py`, шаблоны, стили, тесты, Dockerfile, render.yaml, CI.
- Проверки: `ruff check .` — All checks passed; `pytest -v` — 3 passed;
  `GET /health` → 200 OK.
- Примечание: добавлен `<link rel="icon" href="data:,">` — убран 404 на favicon.

## Этап 1. Документация — 2026-12-14
- Созданы 15 документов в `docs/` (включая `CODE_TOUR`, `CHEATSHEET_THEORY`, `GLOSSARY`).
- Учтены правки ревью: коды статусов задач, 4 порога (min nullable), дедупликация +
  эскалация + автозакрытие + гистерезис, `unknown`, retention, `Query(alias="from")`,
  UI-маршруты демо без ключа, лимиты Render free, насосы НБТ/УНБТ.
- Исправлены Mermaid-диаграммы (IDEF0 без циклов, State с латинскими ID).
- Добавлен `.markdownlint.json` (отключены косметические правила MD022/031/032/040/047/060).

## Этап 2. Модели + БД + автосед — 2026-12-14
- Модели приведены к SPEC 0.3: `rig`, `equipment` (+ `site`, FK на `rig`),
  `passport` (1:1), `maintenance_history`, `regulation` (min-пороги nullable),
  `measurement` (+ индекс `ix_measurement_eq_time`), `maintenance_task`
  (`priority`, `comment`, `closed_reason`; статусы — коды `created`..`cancelled`).
- `app/models/common.py` — общий `utcnow()`; `created_at`/`measured_at` — tz-aware UTC.
- Синтетика: `rig.json`, `equipment.json` (+ `site`), `maintenance_history.json`,
  `regulations.json` (`motor_hours`: только max, `warn_min`/`crit_min` = null).
- `seed.py`: идемпотентный сев (буровая → оборудование → паспорта → история → регламенты),
  понятная `FileNotFoundError` при отсутствии файла синтетики.
- `scripts/init_db.py`: убран `import *`, E402 закрыт `# noqa`; работает и как
  `python scripts/init_db.py`, и как `python -m scripts.init_db`.
- `tests/conftest.py`: `db_engine` (in-memory SQLite + `StaticPool`), `db_session`,
  `seed_minimal`, `client` (`dependency_overrides[get_db]`, без запуска `lifespan`).
- Тесты: `test_models.py` T-M1..T-M5 + `test_seed.py` (3 теста).
- Проверки: `ruff check .` — All checks passed; `pytest -v` — 11 passed;
  `python scripts/init_db.py` → `DB initialized and seeded.` (свежая БД:
  rig=1, equipment=4, passport=4, history=3, regulation=4);
  `uvicorn` → `/health`, `/docs`, `/dashboard` = 200.
- Известное: локальный `data/demo.db` создан до появления `equipment.site`
  (`create_all` не меняет существующие таблицы) — удалить и пересеять при следующем старте.
## Stage 2.1. Подготовка к API (БД, конфиг, CI) — 2026-12-14
- `scripts/init_db.py --reset`: `drop_all` + `create_all` + сев; без флага — прежнее поведение.
- `app/database.py`: `apply_sqlite_pragmas()` → `PRAGMA journal_mode=WAL` для файловой SQLite.
- `pyproject.toml`: ruff (line-length 100, E/F/I/W, py312), pytest (testpaths, filterwarnings);
  попутно исправлены W292/I001/E501 в существующих файлах.
- `Settings`: `retention_hours=72`, `stale_seconds=60`, `auto_close_k=3`; синхронизированы
  `.env.example` и `render.yaml`.
- `requirements.txt`: `pydantic==2.14.4` (зафиксировано вместо `>=2.13.0`).
- CI: шаг `python scripts/init_db.py --reset` после pytest.
- `data/demo.db` пересоздан: колонка `equipment.site`, режим WAL; README/AGENTS — про `--reset`.
- Проверки: `ruff check .` — All checks passed; `pytest -v` — 13 passed
  (добавлен `tests/test_db.py`: WAL + пересоздание схемы);
  `python scripts/init_db.py --reset` → `DB initialized and seeded.`; uvicorn → 200.
- Найдено: посторонний `uvicorn --reload` (PID 11672), запущенный ранее, держал
  `data/demo.db` и блокировал `drop_all`; процесс остановлен.

## Этап 3. API + Pydantic-схемы + тесты — 2026-12-14
- `app/api/deps.py`: реэкспорт `get_db` + `require_api_key` (`X-API-Key`,
  `secrets.compare_digest`, 401).
- `app/schemas/`: `common.py` (коды параметров/приоритетов/статусов через `Literal`),
  `equipment.py` (`EquipmentOut` со `status`, `PassportOut`, `HistoryOut`, `EquipmentStatusOut`),
  `measurement.py` (`MeasurementCreate/Out`), `task.py` (`TaskCreate/Update/Out`),
  все на `ConfigDict(from_attributes=True)`.
- Роутеры: `equipment` (список, карточка, паспорт, измерения с `Query(alias="from"/"to")`),
  `measurements` (POST, 201, 401/404/422), `tasks` (GET/POST/PATCH, переходы 409),
  `status` (светофор, пока `unknown`), `demo` (reset/accident, 404 при `DEMO_MODE=false`).
- `app/api/utils.py`: `as_utc()` — naive → UTC (SQLite хранит время без смещения).
- `app/main.py`: подключены 5 роутеров; теги equipment/measurements/tasks/dashboard/demo.
- `tests/test_api.py`: T-A1..T-A12 (17 тестов), только in-memory SQLite из `conftest`.
- Проверки: `ruff check .` — All checks passed; `pytest -v` — 30 passed;
  `python scripts/init_db.py --reset` → `DB initialized and seeded.`;
  uvicorn → `/health`, `/docs`, `/dashboard`, `/openapi.json` = 200;
  в Swagger 13 путей / 14 операций.
- Осознанно отложено на Этап 4: расчёт `status` в ответах измерений/светофора,
  вызов `check_regulations` из POST /api/measurements, автозакрытие задач.

## Этап 4. Мониторинг: пороги, дедупликация, эскалация, автозакрытие — 2026-12-14
- `app/services/monitoring.py`: `is_critical`, `classify_status` (4 порога, `min` nullable),
  `find_regulation`, `latest_measurement`, `equipment_status` (худший из параметров:
  crit → warn → unknown → ok; `STALE_SECONDS` → unknown), `open_task` (статусы
  created/assigned/in_progress/done), `_last_k_are_ok` (гистерезис по БД),
  `_create_task`, `_auto_close`, `check_regulations`; `ALLOWED_TRANSITIONS` и `STATUS_RANK`
  переехали сюда из роутера.
- `check_regulations`: warn → planned, crit → urgent, planned → crit = эскалация без дубля,
  K подряд ok → `closed` / `closed_reason=auto_ok` / `closed_at`; сессию не коммитит.
- `POST /api/measurements`: `flush` → `classify_status` → `check_regulations` → `commit`;
  в ответе фактический `status` (или `unknown` без регламента).
- `GET /api/equipment`, `GET /api/equipment/{id}`: реальный статус через `equipment_status`.
- `GET /api/dashboard/status`: сортировка `crit → warn → unknown → ok`, затем по `id`.
- Индекс `ix_task_eq_param_status` на `maintenance_task(equipment_id, parameter, status)`.
- Улучшения Этапа 3: `iso_utc` + `field_serializer` (`Z` в `measured_at`/`created_at`/
  `closed_at`), очистка `comment` через `model_fields_set`, `ALLOWED_TRANSITIONS` в сервисе,
  `compare_digest` по `encode()`, `401` + `WWW-Authenticate: ApiKey`, `422` при `from > to`,
  контрактный smoke-тест `app.openapi()`, `closed_reason=cancelled` при отмене.
- `as_utc()` перенесён в `app/models/common.py`; `app/api/utils.py` удалён.
- `tests/test_monitoring.py`: T-MON0..T-MON9 (14 тестов), `tests/test_api.py` — T-A13..T-A16.
- Проверки: `ruff check .` — All checks passed; `pytest -v` — 48 passed;
  `python scripts/init_db.py --reset` → `DB initialized and seeded.`;
  uvicorn → `/health`, `/docs`, `/dashboard`, `/openapi.json` = 200;
  `POST /api/measurements` с `pressure=55` → `status=crit`, задача `urgent`, светофор `crit`.
## Этап 5. Веб-дашборд: HTMX, карточка с Chart.js, UI-демо — 2026-12-14
- `app/web/labels.py`: русские подписи статусов/задач/приоритетов/параметров и
  CSS-классы `badge-ok|warn|crit|unknown` (в API остаются коды).
- `app/web/dashboard.py`: `GET /dashboard` (таблица + активные задачи + demo-кнопки),
  `GET /dashboard/table` (HTMX каждые 5 с), `GET /dashboard/tasks` (каждые 10 с и по
  `HX-Trigger: tasks-changed`), `GET /equipment/{id}` (паспорт, история ТО, график).
- UI-демо без ключа: `POST /dashboard/demo/accident|reset`, только при `DEMO_MODE=true`,
  глобальный in-memory cooldown 10 с → `429`; ответ — фрагмент таблицы + `HX-Trigger`.
- `app/services/demo.py`: общие `ensure_demo_mode`, `trigger_accident`,
  `reset_demo_data`; `/api/demo/accident` теперь тоже прогоняет `check_regulations`
  (раньше задача не создавалась).
- `app/services/seed.py`: `seed_history_if_empty` — после сброса история ТО
  восстанавливается; записи с неизвестным `serial_no` пропускаются с warning.
- `app/services/monitoring.py`: `is_critical_status`, `_auto_close` не затирает
  комментарий оператора.
- Шаблоны: `dashboard.html`, `_equipment_table.html`, `_active_tasks.html`,
  `equipment.html`; `base.html` подключает HTMX 2.0.4 (SRI), Chart.js 4.4.7 — только
  в карточке; обновлены `style.css`, `placeholder.html`, `main.py` (web-роутер).
- `tests/test_web.py`: T-W1..T-W10; `test_monitoring.py` — T-MON10; `test_health.py`
  переведён на тестовую БД (`data/demo.db` не трогается).
- Проверки: `ruff check .` — All checks passed; `pytest -q` — 59 passed;
  `python scripts/init_db.py --reset` → `DB initialized and seeded.`;
  uvicorn → `/health`, `/docs`, `/dashboard`, `/equipment/1`, `/dashboard/table` = 200.
- Браузер (Playwright): HTMX 2.0.4 и Chart.js загрузились (SRI ок, 0 ошибок в консоли);
  автообновление таблицы каждые 5 с (24 запроса за сессию), задач — каждые 10 с;
  авария → «Критично» + задача «Срочная»; сброс → 4 × «Нет данных»;
  график: 1 точка (55 бар) и линии порогов warn/crit.
## Этап 6.5a. Стабилизация: холодный старт, гигиена, фиксы UI/API — 2026-12-14
- Гигиена репозитория (коммит `baee787`): в `.gitignore` добавлены `.kilo/`,
  `.playwright-mcp/`, `data/*.db*`; артефактов агента и БД в индексе не было.
- `app/services/seed.py`: `seed_measurements_if_empty(db)` — если измерений нет,
  проигрывает `measurements_scenario.json` (6 шагов × 4 параметра, шаг 10 мин)
  назад от `now(UTC)` (~50 минут истории) для `SN-001`; идемпотентно.
- `app/main.py` (`lifespan`): после `seed_if_empty` вызываются
  `seed_measurements_if_empty` и `close_stale_tasks` + commit; `scripts/init_db.py`
  также сеет измерения (в т.ч. при `--reset`).
- Stale-закрытие при старте: открытые задачи (`created`/`assigned`/`in_progress`/`done`)
  с последним измерением старше эффективного порога → `cancelled`,
  `closed_at=now(UTC)`, `closed_reason="stale_restart"`, комментарий
  «закрыто при рестарте: данные устарели» (только если пуст), логируется.
  Задачи без измерений не трогаются.
- `app/config.py`: `demo_stale_seconds=300` + свойство `stale_limit_seconds`
  (DEMO_MODE → 300 с, прод → `STALE_SECONDS=60`); ADR-013. `equipment_status`
  и `close_stale_tasks` используют эффективный порог.
- `app/services/monitoring.py`: `equipment_status` переписан на один запрос
  (`latest_measurements` с `ROW_NUMBER() OVER (PARTITION BY parameter ...)`) —
  устранён N+1; `latest_measurement` оставлен для точечных проверок.
- UI-фиксы: HTMX-опросы только при `document.visibilityState==='visible'`;
  `role="status"` у `#demo-status`; `title` у бейджей статусов (`labels.status_title`);
  карточка без измерений показывает «Нет измерений за период»; `/equipment/{id}`
  при 404 отдаёт HTML-шаблон `404.html` со ссылкой на `/dashboard` (API 404 — JSON).
- Документы: ADR-012 (разрыв BRD↔SPEC: MVP = центральный контур, Edge/VSAT и
  offline-синк — фаза 2), BRD §2.1 (индустриальные оценки) и §3.1 (сноска BR-02/BR-07),
  SPEC §3.1 (`closed_reason` + `stale_restart`), ADR-013.
- Тесты: `test_seed.py` T-SEED1..3, `test_monitoring.py` T-MON11..14 (+ эффективный
  порог в T-MON5b), `test_web.py` — visibility, title, HTML-404, T-W11.
- Проверки: `ruff check .` — All checks passed; `pytest -q` — 67 passed;
  `python scripts/init_db.py --reset` → `DB initialized and seeded.` (в `measurement`
  24 строки); uvicorn → `/health`, `/dashboard`, `/equipment/1`,
  `/api/dashboard/status` = 200; `/api/dashboard/status` после reset: SN-001 `ok`,
  остальные `unknown`.
## Этап 6.5b. HMI-редизайн, темы, журнал событий — 2026-12-14
- `4d68368`: HMI-палитра, светлая/тёмная темы (`data-theme`, localStorage), подсказки
  демо-режима, журнал событий на дашборде (`_events_log.html`).
- `d849faa`: исправлена регистрация `GET /dashboard/events`; T-W12 зелёный.

## Этап 6.5b-redo. HMI-редизайн (повтор): темы, переключатель, журнал событий — 2026-12-14
- `app/static/style.css` переписан на `:root` (светлая) + `[data-theme="dark"]`:
  палитра из ТЗ, радиусы ≤ 4px, без теней/градиентов; IBM Plex Sans/Mono,
  `tabular-nums`; таблицы `data-table`/`events-log`/`tasks-table` на
  `--table-bg`/`--table-stripe`/`--table-border`.
- `base.html`: один видимый `#theme-toggle` в topbar, `data-theme="light"`, ранний
  inline-скрипт чтения `localStorage`, переключение light/dark с сохранением;
  футер «Пилот АСУ ТП…»; подключения HTMX 2.0.4 и Chart.js с SRI не изменены.
- `dashboard.html`: полоса «ТЕСТОВЫЙ КОНТУР · DEMO_MODE», «БУ Северная-7 · Насосный
  блок», версия `v0.1.0 · demo`, «обновлено N с назад», «канал: VSAT (демо)»,
  примечание «Доступно раз в 10 секунд»; visibility-триггеры HTMX 5/10/30 с сохранены;
  значение и единица статуса дозаполняются из `GET /api/equipment/{id}/measurements`.
- `_equipment_table.html`: статус + значение/единица + CSS-мини-шкала; для `unknown` —
  «— нет свежих данных»; `title` бейджей сохранён.
- `_events_log.html`, `_active_tasks.html`, `_process_card.html`, `equipment.html`,
  `404.html`: inline-стили убраны, используются классы и переменные темы; Chart.js
  перекрашивается из CSS-переменных (пороги — пунктир warn/crit, легенда числом),
  пустой график — «Нет измерений за период».
- Тесты: T-W13..T-W18 (тема и переключатель, переменные CSS, `/dashboard/events` без
  inline-стилей, HMI-полоса и примечание, mini-scale); T-W1..T-W14 без ослабления.
- Проверки: `ruff check .` — All checks passed; `pytest -q` — 91 passed;
  `python scripts/init_db.py --reset` → `DB initialized and seeded.`;
  uvicorn (8019) → `/health`, `/dashboard`, `/equipment/1`, `/dashboard/events` = 200.
- Браузер (Playwright): светлая тема по умолчанию, переключатель виден, меняет тему и
  сохраняет её после reload; в тёмной теме таблица журнала тёмная (`rgb(27,38,46)`),
  текст светлый; 0 ошибок консоли при обычной загрузке; HTMX-обновления работают,
  cooldown 10 с даёт ожидаемый `429` и сообщение в `#demo-status`.

## Этап 6.6a. Карточка инициативы — 2026-12-14
- `98f218b`: `docs/INITIATIVE_CARD.md` в стиле корпоративного ФТТ (120 строк).

## Этап 6.6b. SPEC в стиле ФТТ — 2026-12-14
- `a94c32f`: `docs/SPEC.md` дополнен шапкой ФТТ и разделами 4.1–4.14, 6;
  существующие разделы 1–9 сохранены.

## Этап 6.6c. TEST_SCENARIOS как ПМИ — 2026-12-14
- `82abfa1`: `docs/TEST_SCENARIOS.md` переименован в ПМИ, добавлены разделы 4–8
  (объект/цель, виды испытаний, порядок, передача на поддержку, гарантия).

## Этап 6. Демо-режим: симулятор и retention — 2026-12-14
- `app/services/simulator.py`: `load_scenario`, `SimulatorState`, `simulator_step`
  (сценарий из `data/synthetic/measurements_scenario.json`, оборудование по
  `equipment_serial`, каждое измерение прогоняется через `check_regulations`,
  commit на шаг; неизвестный serial_no → `[]`); `simulator_loop` — фоновый
  asyncio-цикл, шаг через `await asyncio.to_thread`, интервал 8 с.
- `motor_hours` пишется раз в `MOTOR_HOURS_EVERY_N_STEPS = 5` шагов и растёт
  монотонно от последнего значения в БД/сценария.
- `app/services/retention.py`: `purge_old_measurements(db, retention_hours)`
  (по умолчанию `RETENTION_HOURS` из настроек, задачи не затрагивает) и
  `retention_loop` (фоновая проверка раз в 10 мин через `asyncio.to_thread`).
- `app/main.py` (`lifespan`): первичная очистка retention при старте; фоновые
  задачи `retention_loop` всегда и `simulator_loop` при `DEMO_MODE=true`;
  корректная отмена и ожидание задач в `finally`.
- `scripts/simulate_dynamics.py`: CLI-обёртка (`--steps`, `--interval`) с
  автоседом при пустой БД и отдельной сессией на шаг.
- Тесты: `tests/test_simulator.py` (T-SIM1..4), `tests/test_retention.py`
  (T-RET1..3).
- Проверки: `ruff check .` — All checks passed; `pytest -q` — 77 passed;
  `scripts/simulate_dynamics.py --steps 3 --interval 0` — шаги пишут измерения;
  `TestClient` с lifespan — `/health` = 200, фоновые задачи отменяются без зависаний.
## Этап 8. Process mining + P0/P1-правки аудита — 2026-12-14
- `app/models/event.py`: таблица `task_event` (task_id FK, ts, activity, actor, details,
  индекс `(task_id, ts)`); экспорт модели в `app/models/__init__.py`.
- События пишут `monitoring` (`created`, `escalated_warn_to_crit`, `auto_closed`,
  `cancelled`) и POST/PATCH задач (`created` и коды статусов, actor=`api`); сброс демо
  удаляет события вместе с задачами.
- `app/services/process_analytics.py`: MTTR (медиана), доля автозакрытий, эскалации,
  просроченные (60 мин), карта переходов, строки event log для CSV.
- API: `app/api/process.py` — `GET /api/process/summary`, `GET /api/process/export.csv`;
  схемы в `app/schemas/process.py`.
- Дашборд: карточка «Процесс ТО» (`_process_card.html`) и HTMX-фрагмент
  `GET /dashboard/process` (30 с / `tasks-changed`); подписи activity в `labels.py`.
- P0/P1: `Dockerfile` копирует `data/`; `app/logging_config.py` (dictConfig, stdout,
  `LOG_LEVEL`, default INFO); `LOG_LEVEL` в config/.env.example/render.yaml;
  удалён `dashboard.py.bak`, `*.bak` в `.gitignore`; `.markdownlint.json` в индексе;
  `python-multipart` и неиспользуемый `SECRET_KEY` убраны; `/health` и `/` — sync;
  предупреждение при дефолтном `API_KEY`.
- Документы: ADR-016, SPEC §4.6.2/§4.7/§4.11, API.md, PLAN.md, PROGRESS.md.
- Тесты: `tests/test_process.py` T-P1..T-P10 (аналитика, API, CSV, дашборд, события
  monitoring и PATCH).
- Проверки: `ruff check .` — All checks passed; `pytest -q` — 87 passed;
  `python scripts/init_db.py --reset` → `DB initialized and seeded.`;
  uvicorn (8019) → `/health`, `/docs`, `/dashboard`, `/api/process/summary`,
  `/api/process/export.csv` = 200; INFO-логи приложения видны в stdout.
  Docker локально недоступен (`docker` не установлен), поэтому образ не собирался;
  риск `FileNotFoundError` устранён добавлением `COPY data ./data`.
## Этап 7. Упаковка, устойчивость и quality gates — 2026-12-14
- Устойчивость:
  - `app/database.py`: `PRAGMA busy_timeout=5000` рядом с WAL.
  - `app/services/resilience.py`: `run_with_lock_retry` (3 попытки, пауза,
    логирование) для `database is locked`; применён в симуляторе, retention и
    `POST /api/measurements` (после попыток — `503`).
  - `app/models/measurement.py`: индекс `ix_measurement_measured_at`.
  - `app/services/retention.py`: удаление батчами по 1000 с коммитом на батч.
- Настройки: `simulator_interval_seconds=8`, `retention_interval_seconds=600`,
  `motor_hours_every_n_steps=5`, `open_overdue_minutes=60`; синхронизированы
  `.env.example` и `render.yaml`; использованы в simulator/retention/analytics.
- Фоновые задачи: `tests/test_lifespan.py` — retention всегда, simulator только
  при `DEMO_MODE=true`, отмена без ошибок, ошибка цикла логируется и не роняет
  приложение.
- Quality gates: `pytest-cov==6.0.0`, `[tool.coverage.*]` (порог 75 %), CI
  `pytest --cov=app`, `.pre-commit-config.yaml` (ruff), `.github/dependabot.yml`
  (pip + actions, weekly).
- API: пагинация `GET /api/tasks?limit=&offset=` и `GET /api/equipment?limit=&offset=`
  (default 100/0, max 500), формат ответов не изменён. `docs/API.md` обновлён.
- Документы: `README.md` переписан (демо, скриншоты, Mermaid, быстрый старт,
  решения, roadmap, адаптация), `docs/CODE_TOUR.md` переписан, ADR-017..020,
  PLAN/PROGRESS/TEST_SCENARIOS синхронизированы.
- `docker-compose.yml`: app + 8000:8000, `DEMO_MODE=true`,
  `DATABASE_URL=sqlite:///./data/demo.db`, `API_KEY`, volume `./data`.
  Docker в окружении отсутствует — `docker compose up` не запускался.
- Скриншоты light/dark: `docs/assets/dashboard-light.png`,
  `docs/assets/dashboard-dark.png` (Playwright, локальный uvicorn).
- Проверки: `ruff check .` — All checks passed; `pytest -q --cov=app` — 105 passed,
  coverage 94.79 % (порог 75 %); `python scripts/init_db.py --reset` →
  `DB initialized and seeded.`; uvicorn smoke: `/health`, `/dashboard`,
  `/dashboard/events`, `/equipment/1`, `/api/process/summary`,
  `/api/process/export.csv` → 200.

## Этап 8.1. Реалистичная история измерений и PDF-руководства — 2026-12-14
- Синтетика: `scripts/generate_history.py` → `data/synthetic/measurements_history.json`
  (30 дней × 24 ч × 4 параметра = 2880 точек, seed=20261214, SN-001).
  Давление 30–48 бар + 2 пика 52.5/54; температура 45–66 °C + 82/74;
  вибрация 2–6 мм/с + 12/9.2; `motor_hours` строго монотонно 1200 → 1919.
- `app/services/seed.py`: `seed_measurements_history_if_empty` (<500 строк, идемпотентно,
  `measured_at = now(UTC) − N ч`); вызывается в `lifespan` и `init_db --reset` до
  короткого сценария (он остаётся фолбэком и не дублирует историю).
- `Settings.effective_retention_hours`: `DEMO_RETENTION_HOURS=720` в демо,
  `RETENTION_HOURS=72` в проде (ADR-021); история не удаляется при старте.
- Карточка: `?period=day|week|month`, запрос по окну 24/168/720 ч, подписи оси X
  `HH:MM` / `DD.MM`, прореживание до 144/336/720 точек; подсказка про выбор
  параметра и периода; «Нет измерений за период».
- API: `GET /api/equipment/{id}/measurements` — max `limit` поднят до 1500.
- `scripts/generate_manuals.py` + 4 валидных PDF-заглушки в `app/static/manuals/`;
  `GET /equipment/{id}/manual` → `application/pdf` + `Content-Disposition: attachment`.
- UX: на дашборде подсказка «Нажмите на модель или кнопку «Карточка»…»; модель и
  кнопка уже ведут на карточку.
- Тесты: T-SEED4/5, T-A19, T-W19..T-W22, T-RET5; `test_lifespan` учитывает новый сев.
- Проверки: `ruff check .` — All checks passed; `pytest -q --cov=app` — 113 passed,
  coverage 94.48 %; `init_db --reset` → 2880 строк (по 720 на параметр), размах 719 ч,
  самая старая точка ≈29.96 дней, `motor_hours` 1200 → 1919 монотонно;
  uvicorn (8019): `/dashboard`, `/equipment/1`, `/equipment/1?period=day`,
  `/api/equipment/1/measurements?limit=720` (720, sorted), `/static/manuals/pump_unbt950.pdf`,
  `/equipment/1/manual` → 200.
- Браузер: месяц — 720 точек и подписи `DD.MM`; `period=day` — 24-часовое окно и
  `HH:MM`; переключение параметра на моточасы даёт монотонный рост; PDF отдаётся
  200 `application/pdf` с `attachment`.

## Stage 8.2. Process mining spec, project passport, docs sync (neutral) — 2026-12-18
- Созданы `docs/PROCESS_MINING_SPEC.md` (9 разделов: понятия, цели, границы, события,
  модель данных, DDL/SQL, правила пересборки, метрики, трассируемость) и
  `docs/PROJECT_PASSPORT.md` (шифр IT-P-01, обезличенно: роли без ФИО, сроки, KPI,
  бюджет «уточняется», риски со ссылкой на BRD §7, источники).
- Синхронизированы `INITIATIVE_CARD.md` (этапы 8 и 8.1, ссылки), `DIAGRAMS.md`
  (ER event log, BPMN процесса ТО, sequence process mining), `API.md`, `GLOSSARY.md`,
  `DECISIONS.md` (ADR-022 и ADR-023; ADR-021 занят retention этапа 8.1), `README.md`.
- Обезличены упоминания корпоративных шаблонов и учётных продуктов в `docs/`
  (заменены на нейтральные «учётная система ТОиР», «электронные таблицы» и т.п.).
- Код, API и тесты не менялись.
- Проверки: `ruff check .` — All checks passed; `pytest -q` — 113 passed;
  `npx markdownlint-cli2` по 12 изменённым/новым документам — 0 issues.

## Этап 8.2b. Data Governance pack — 2026-12-18
- Созданы документы (обезличенно, только `docs/` и `README.md`; код, API и тесты не менялись):
  - `docs/AS_IS_TO_BE.md` — AS-IS → TO-BE по 4 разрезам (процесс ТО, данные,
    каналы связи, интерфейсы), риски и критерии успеха.
  - `docs/ROI_MODEL.md` — гипотетическая ROI-модель (`N × C × T × K − Затраты`),
    допущения, справочная чувствительность и оговорки.
  - `docs/DATA_QUALITY.md` — измерения качества, обязательные поля, коды/диапазоны,
    уникальность/дедупликация/идемпотентность, свежесть/retention, FK/orphan,
    правила event log, SQL- и pytest-примеры.
  - `docs/DATA_GOVERNANCE.md` — цели/принципы, роли Data Owner/Steward/Custodian,
    домены, процессы, Data Lineage (Mermaid + таблица), шаблон и примеры Data Contract
    (`measurement`, `task_events`).
  - `docs/DATA_DICTIONARY.md` — таблицы, поля SQLite/Pydantic, ограничения, примеры,
    справочники кодов и связь с API/диаграммами.
  - `docs/RACI.md` — роли и матрица ответственности по 14 действиям процесса ТО.
- Расширен `docs/GLOSSARY.md` разделами 8–14 (обследование/требования, process mining,
  нотации, производство/системы, данные/аналитика, тестирование/внедрение, управление),
  без дублей существующих терминов.
- `docs/DECISIONS.md`: ADR-024 (Data Governance в MVP: документы, роли, contract,
  словарь; каталог/MDM/lineage-автоматизация — фаза 2), ADR-025 (ROI-модель
  гипотетическая; ФЭМ/IRR/NPV — вне MVP), примечание о нумерации.
- `README.md`: новые документы в «Документации», Data Governance/Lineage/Contract
  в «Что дальше», ADR-024/025 в «Принятых решениях», обновлена структура `docs/`.
- Нейтральность: запрещённые названия компаний/вендоров/продуктов отсутствуют
  (поиск по 9 изменённым/новым файлам — 0 совпадений).
- Проверки: `ruff check .` — All checks passed; `pytest -q` — 113 passed;
  `npx markdownlint-cli2` по 9 файлам — 0 issues; `git diff --check` — чисто.

## Этап 8.3. Корректировка состава насосного блока, 13 параметров и 24 регламента — 2026-12-18
- Состав блока уточнён под реальную БУ (5 единиц): 2 буровых УНБТ-950L (`mud_pump`/`main`,
  SN-001/002), 2 питающих Derrick Premium 250 / ГШН DE 250 (`charge_pump`/`charge`,
  SN-003/004), 1 вспомогательный ШН-150 (`aux_pump`/`aux`, SN-005). В `equipment.json`
  добавлены `type`, `role`, `inventory_no`, `pdf_manual_url` (3 PDF-руководства).
- Документы оборудования (10 файлов: 9 исходных документов БУ + компилятивный
  `08_pump_unbt_950_spec.md`) хранятся локально и в публичный репозиторий не включены;
  перечень источников — `docs/SOURCES.md`.
- `ParameterCode` расширен до 13 кодов (без legacy `pressure`/`temperature`);
  `regulations.json` — 24 регламента (13 `mud_pump` / 6 `charge_pump` / 5 `aux_pump`),
  инвариант «min nullable, max NOT NULL» сохранён (для min-only заданы верхние
  границы). `Equipment.role` (`nullable`) и `EquipmentOut.role` добавлены аддитивно.
- Синтетика: `measurements_scenario.json` — 6 шагов (`ok, ok, warn, warn, crit,
  recovery`) × 5 единиц × 43 значения = 258 значений, последний шаг — норма для всех;
  `measurements_history.json` — 30 960 точек (5 единиц / 43 ряда × 720), последние
  точки всех рядов в норме, `motor_hours` строго возрастает. `maintenance_history.json`
  — 6 записей (по единице).
- `seed.py`: поддержка `role`, валидация `regulation.equipment_type` по типам
  оборудования, мультиединичный сценарий/история. `simulator.py`: словарь
  `motor_hours` по `serial_no`, запись всех единиц/параметров, монотонные моточасы
  раз в N шагов. `demo.py`: динамический выбор параметра аварии (`pressure_discharge`
  → `pressure` → первый регламент типа).
- UI: русские подписи 13 параметров, типов и ролей (`labels.py`), колонка
  «Тип / роль» в таблице дашборда, метаданные `#parameter-meta` на дашборде,
  селектор параметров и подсказка о зависимости давления от диаметра поршня в карточке.
- Документация синхронизирована: `SPEC.md` (§3.1–3.2, §5–6, FR-01/03/04), `API.md`,
  `BRD.md` §3.1, `DATA_DICTIONARY.md`, `DATA_QUALITY.md`, `DATA_GOVERNANCE.md`,
  `GLOSSARY.md`, `DECISIONS.md` (ADR-026), `README.md`, `INITIATIVE_CARD.md`,
  `PROJECT_PASSPORT.md`, `AS_IS_TO_BE.md`, `CODE_TOUR.md`, `USER_STORIES.md`,
  `TEST_SCENARIOS.md`, `AGENTS.md`.
- Тесты обновлены: `test_seed`, `test_simulator`, `test_api`, `test_web`,
  `test_monitoring`, `test_process`, `test_retention`, `test_models`, `test_db`.
- Проверки: `ruff check .` — All checks passed; `pytest -q` — 114 passed;
  `python scripts/init_db.py --reset` → `DB initialized and seeded.`; uvicorn smoke
  (`/health`, `/docs`, `/dashboard`, `/equipment/1`, `/equipment/3`,
  `/api/dashboard/status`, `/api/process/summary`, `/api/equipment`) — 200;
  `git diff --check` — чисто.

## Этап 7 (финальная упаковка, закрытие P1/P2 аудита) — 2026-12-18 (пункт PLAN «Этап 7»)
- Завершена финальная упаковка поверх коммита `6482aed`: `/health` возвращает `background`
  со статусами retention/симулятор; `lifespan` обновляет статусы при старте/остановке,
  `_spawn_background` помечает завершение задач.
- Устойчивость и эксплуатация (A1–A5): SQLite `busy_timeout=5000` + WAL,
  `run_with_lock_retry` в симуляторе/retention/POST измерений, батчевый retention по 1000
  и индекс `ix_measurement_measured_at`, интервалы в `Settings`/`.env.example`/`render.yaml`,
  тесты lifespan/resilience/pragma, ADR-017…020 — проверено повторно.
- Инженерное качество и упаковка (B1–B4, C1–C5): coverage `fail_under=75` + CI `pytest --cov`,
  pre-commit и Dependabot, пагинация `/api/tasks` и `/api/equipment`, бейдж CI,
  синхронизированы README/CODE_TOUR/API/PLAN, добавлены `LICENSE`, `SECURITY.md`,
  `docs/internal/CHECKLIST_STATUS.md`.
- Docker: `HEALTHCHECK` в `Dockerfile`, комментарий про SECRET_KEY и volume в
  `docker-compose.yml`, CI-job `docker build` + smoke `/health`/`/dashboard`.
  Локально Docker не запускался (команда `docker` отсутствует).

### Проверки
- `ruff check .` — All checks passed.
- `pytest -q` — 114 passed; `pytest --cov=app` — 93.83 %, порог 75 % пройден.
- `python scripts/init_db.py --reset` — `DB initialized and seeded.`
- uvicorn (порт 8123): `/health`, `/dashboard`, `/dashboard/events`, `/equipment/1`,
  `/api/process/summary`, `/api/process/export.csv` — 200; `/health.background` =
  `{"retention":"running","simulator":"running"}`.
- Чистая имитация клона: копия без `.git`/`.venv`/БД → `py -3.12 -m venv .venv` →
  `pip install -r requirements.txt` → `init_db --reset` → `/health`, `/docs`,
  `/dashboard`, `/api/tasks` — 200.
- Живое демо: `/health` и `/dashboard` на Render — 200 (DEMO_MODE=true).
- YAML CI/compose/pre-commit/dependabot валиден; `git diff --check` — чисто.
- Коммит: создаётся после этой записи; хэш — в `git log -1 --format="%h %s"` и финальном отчёте.

### Изменено
- `app/main.py`, `tests/test_health.py`, `tests/test_lifespan.py` — статусы фоновых задач.
- `docs/API.md`, `docs/TEST_SCENARIOS.md` — `/health.background`, сценарий T-LIFE5.
- `README.md`, `docs/CODE_TOUR.md`, `docs/PLAN.md` — финальная упаковка, 7 ADR-пунктов,
  лицензия/безопасность, этапы 8.1–8.3 отмечены выполненными.
- `Dockerfile`, `docker-compose.yml`, `.github/workflows/ci.yml` — healthcheck и docker job.
- `_Reports/structure_report.md`, `report.ps1` — правки вне этапа, в коммит не входят.

### Создано
- `docs/internal/CHECKLIST_STATUS.md` — состояние проекта по `docs/internal/CHECKLIST.md`.
- `LICENSE` (MIT), `SECURITY.md` — лицензия и политика безопасности.
- `docs/internal/CHECKLIST.md` — чек-лист добавлен в репозиторий.

### Известные проблемы / отложено
- Docker локально недоступен: конфигурация и CI проверены синтаксически, образ не собран.
- `ruff format --check .` предлагает переформатировать 51 файл; форматтер не внедрён
  (в хуках и CI только `ruff check`).
- `_Reports/structure_report.md` и `report.ps1` остаются отслеживаемыми; удаление — отдельный этап.
- Rate limiting/SSO, PostgreSQL + Alembic, XES/pm4py — фаза 2 (ADR-017…019, README).
- Gate R чек-листа формально не закрыт: 13 Must-пунктов ◐; детали — в `docs/internal/CHECKLIST_STATUS.md`.

### Следующий шаг
- Дождаться зелёного CI на удалённой ветке; затем при необходимости clean-up служебных файлов
  и внедрение форматтера/автосканера секретов отдельным этапом.

## Этап 8.4. Широкий layout, favicon/OG, случайные аварии и главная — 2026-12-20
- Layout: `.container` расширен до 1400 px (1500 px на широких экранах), `margin: 0 auto`,
  `padding: 0 24px`; таблицы и график — на 100 % ширины, адаптивные брейкпоинты сохранены.
- Метаданные: `app/static/favicon.svg` и `app/static/og-image.png` (1200×630); в `base.html` — favicon,
  `meta description`, Open Graph (`og:title/description/type/url/image`) и Twitter card
  `summary_large_image`.
- Главная `/`: заголовок «Цифровая буровая — пилот мониторинга насосного блока»,
  состав блока (2× УНБТ-950L, 2× Derrick Premium 250, 1× ШН-150), паспорта, регламенты, задачи ТО,
  process mining, блок «Что посмотреть» и ссылка «Перейти на дашборд»; `/docs` и `/health` сохранены.
- Симулятор: на шаге случайно выбираются 0–2 crit-пары `(equipment, parameter)`
  (детерминированный `simulator_seed`, default 42), остальные параметры — `ok`/лёгкий `warn`;
  первый шаг после старта/сброса — все `ok`; `motor_hours` исключён из случайных crit.
  Периодическая имитация обрыва связи: 3 шага из каждых 10 одна единица не пишет,
  её статус становится `unknown` (подпись «нет свежих данных (имитация обрыва связи)»).
- Интервал симулятора — 120 с (`simulator_interval_seconds`) в `config.py`, `.env.example`,
  `render.yaml`. В `DEMO_MODE` добавлена кнопка «Следующий шаг»
  (`POST /dashboard/demo/step`, cooldown 10 с); «Авария» и «Сброс демо» сохранены.
- После `python scripts/init_db.py --reset` и при старте последние измерения всех единиц — `ok`.
- Тесты: `tests/test_simulator.py` (T-SIM1b, T-SIM2b–d, T-SIM6, детерминизм, обрыв),
  `tests/test_seed.py` (T-SEED6–7), `tests/test_web.py` (T-W23–T-W27, кнопка шага,
  favicon/OG, главная, CSS, подпись `unknown`).
- Проверки: `ruff check .` — All checks passed; `pytest -q` — 126 passed;
  `pytest --cov=app` — 93.66 % (порог 75 %); `python scripts/init_db.py --reset` —
  `DB initialized and seeded.`, после reset все 5 единиц `("ok", [])`.
- Uvicorn smoke (порт 8125): `/`, `/dashboard`, `/equipment/1`, `/static/favicon.svg`,
  `/static/og-image.png`, `/docs`, `/dashboard/events`, `/api/process/summary`,
  `/api/process/export.csv` — 200; `POST /dashboard/demo/step` ×2 — 200;
  `/api/dashboard/status` после шагов — 1 crit (2 параметра) и 4 ok.
- Изменено: `app/config.py`, `.env.example`, `render.yaml`, `app/services/simulator.py`,
  `app/services/demo.py`, `app/web/dashboard.py`, `app/main.py`, `app/web/labels.py`,
  `app/templates/base.html`, `dashboard.html`, `placeholder.html`, `_equipment_table.html`,
  `app/static/style.css`; создано: `app/static/favicon.svg`, `app/static/og-image.png`.

## P1 аудита 2026-12-20

### A-01. Сброс демо возвращает зелёный светофор — 2026-12-20
- `reset_demo_data` после очистки вызывает `seed_if_empty` → `seed_history_if_empty` →
  `seed_measurements_if_empty`: после `POST /api/demo/reset` и `POST /dashboard/demo/reset`
  все 5 единиц — `ok`, активных задач нет, измерения восстановлены (UAT-05).
- Тесты: `tests/test_web.py::test_demo_reset_clears_data` (T-W5) и
  `tests/test_api.py::test_demo_reset` (T-A11c) переведены на полный сев и проверяют 5×`ok`,
  наличие измерений и отсутствие задач.
- Документация: `docs/API.md`, `docs/SPEC.md` — семантика reset обновлена на «зелёный» сценарий.
- Проверки: `ruff check .` — All checks passed; `pytest -q` — 126 passed.

### A-02. Безопасность: fail-fast ключа, security-заголовки и CSRF-проверка UI — 2026-12-20
- `app/config.py`: `DEFAULT_API_KEY`; `lifespan` при `APP_ENV=production` и дефолтном
  `API_KEY` завершает запуск с `RuntimeError`, в остальных окружениях — предупреждение в лог.
- `app/main.py`: middleware добавляет ко всем ответам CSP (allowlist jsDelivr, Google Fonts
  и favicon FastAPI для `/redoc`; `frame-ancestors 'none'`; `unsafe-inline`/`unsafe-eval`
  для inline-скриптов шаблонов и HTMX), `X-Content-Type-Options`, `X-Frame-Options`,
  `Referrer-Policy`, `Permissions-Policy`; в production — `Strict-Transport-Security`.
- `app/web/dashboard.py`: UI POST `/dashboard/demo/*` сверяют `Origin`/`Referer` с `Host`
  и возвращают `403` до cooldown и без изменения БД; запросы без заголовков допускаются.
- `/docs` и `/redoc` оставлены открытыми в публичном демо (осознанное решение).
- Тесты: `tests/test_lifespan.py` (T-SEC1–2), `tests/test_security.py` (T-SEC3–5).
- Документация: `SECURITY.md`, `docs/API.md`, `docs/SPEC.md` (раздел 4.4).
- Проверки: `ruff check .` — All checks passed; `pytest -q` — 131 passed.

### A-03. Целостность БД: FK, частичный уникальный индекс и 409 — 2026-12-20
- `app/database.py`: `apply_sqlite_pragmas` включает `PRAGMA foreign_keys=ON` для всех
  SQLite (включая in-memory); WAL и `busy_timeout=5000` сохранены. `tests/conftest.py`
  применяет прагмы к тестовому движку.
- `app/models/task.py`: `OPEN_TASK_STATUSES` перенесён в модель и реэкспортирован из
  `app/services/monitoring.py`; добавлен частичный уникальный индекс
  `ux_task_open_eq_param` по `(equipment_id, parameter)` для открытых статусов.
- `app/services/monitoring.py`: `_create_task` создаёт задачу в savepoint, ловит
  `IntegrityError` (гонка) → `None`; `check_regulations` повторно ищет существующую
  задачу и эскалирует/не понижает приоритет. `POST /api/tasks` проверяет открытую
  задачу и возвращает `409` (включая гонку `IntegrityError`), неизвестное оборудование — `404`.
- Тесты: `tests/test_db.py` (FK file/memory), `tests/test_integrity.py` (T-INT1…T-INT10),
  адаптированы `tests/test_models.py` и `tests/test_api.py::test_tasks_pagination`.
- Документация: `docs/API.md` (`POST /api/tasks` → `409`), `docs/SPEC.md` (FK, индекс, §3.4, §4).
- Проверки: `ruff check .` — All checks passed; `pytest -q` — 147 passed;
  `python scripts/init_db.py --reset` — `DB initialized and seeded.`

### A-04. Производительность дашборда и API на 30-дневной истории — 2026-12-20
- `app/models/measurement.py`: индекс `ix_measurement_eq_param_time` по
  `(equipment_id, parameter, measured_at)` (схема пересоздана через
  `python scripts/init_db.py --reset`).
- `app/services/monitoring.py`: `latest_measurements` фильтрует свежесть
  (`measured_at >= now - stale_limit_seconds`) до `ROW_NUMBER()`; добавлены
  `_status_from_latest` и `equipment_statuses` (пакетный светофор: 1 запрос
  регламентов + 1 запрос измерений на все единицы, без N+1).
- `app/api/equipment.py`, `app/api/status.py`: списки и светофор используют
  `equipment_statuses` — константное число запросов.
- `app/web/dashboard.py`: `_equipment_rows` — пакетный светофор; `_active_tasks` —
  модели оборудования одним `IN`-запросом; `_events_log` — оборудование и регламенты
  загружаются один раз (без `db.get`/`find_regulation` на строку); `_chart_payload` —
  все серии одним запросом с `ROW_NUMBER()` + кэш подписей `_tick_label`; на карточке
  регламенты читаются один раз и переиспользуются для статуса и графика.
- `app/services/process_analytics.py`: `get_process_summary` считает MTTR и долю
  автозакрытий по одному списку closed-задач; `open_overdue` — `COUNT` в SQL;
  `process_map` ограничен последними `PROCESS_MAP_TASK_LIMIT=1000` задачами и читает
  только нужные колонки событий.
- Тесты: `tests/test_performance.py` (T-PERF1–7): индекс, фильтр свежести,
  константное число SQL-запросов для `/dashboard/table`, `/equipment/{id}`,
  `/api/equipment`, `/api/dashboard/status`, `/dashboard/tasks`, `/dashboard/events`.
- Документация: `docs/SPEC.md` (индекс, §4.2).
- Проверки: `ruff check .` — All checks passed; `pytest -q` — 154 passed;
  `python scripts/init_db.py --reset` — `DB initialized and seeded.`
- Бенчмарк на демо-БД (30 960 измерений, локально, медиана 5 прогонов):
  `/dashboard/table` — ~11 мс, `/equipment/1?period=month` — ~82 мс (max ~146 мс),
  `/api/equipment` — ~10 мс, `/api/dashboard/status` — ~10 мс, `/dashboard/events` —
  ~9 мс, `/dashboard/process` — ~9 мс (все < 200 мс).

### A-05. Остаточный дрейф документации и конфигов — 2026-12-20
- `.env.example` и `render.yaml`: добавлен `DEMO_STALE_SECONDS=300` (управляет
  демонстрацией обрыва связи в `DEMO_MODE`); в `render.yaml` также явно задан `APP_NAME`.
- `docs/DATA_QUALITY.md`: «114 тестов на этапе 8.3» помечено как историческое значение,
  актуальный счёт — по `pytest -q`.
- Тесты: `tests/test_config_sync.py` (T-CONF1–3) сверяют набор env-ключей `Settings`,
  `.env.example` и `render.yaml` (без платформенного `PYTHON_VERSION`) и наличие
  `DEMO_STALE_SECONDS=300`.
- Проверки: `ruff check .` — All checks passed; `pytest -q` — 157 passed;
  `python scripts/init_db.py --reset` — `DB initialized and seeded.`

## Этап 8.6. Гигиена репозитория, главная на всю ширину, легенда статусов и справочник диаметра поршня — 2026-12-20
- Гигиена: удалён связанный worktree `.kilo/worktrees/jungle-broccoli` и каталог `.kilo`,
  а также `_Reports/structure_report.md`, `report.ps1`, `.playwright-mcp/`, `.coverage`;
  `.gitignore` уже игнорирует `_Reports/`, `report.ps1`, `opencode.json`, `.kilo/`,
  `.playwright-mcp/`; локальный `opencode.json` не отслеживается и сохранён.
- Главная (`app/templates/placeholder.html`, `app/static/style.css`): снят лимит
  `max-width: 960px` у `.landing p/ul` — текст на всю ширину контейнера (1400 px;
  1500 px при ширине экрана ≥1600 px); добавлен абзац о телеметрии/измерениях, графиках и
  статусах, уведомлениях и задачах, истории измерений и обслуживания, технической
  документации, журнале обслуживания и актах с выгрузкой; сохранены «Что посмотреть» и
  кнопки; добавлен блок «Как читать статусы» с бейджами `ok/warn/crit/unknown`,
  пояснениями `warn_max/crit_max` (верхняя граница), `warn_min/crit_min` (нижняя,
  nullable для счётчиков вроде `motor_hours`) и правилом «цветом выделяется только
  отклонение; норма — приглушённый серый».
- Карточка (`app/templates/equipment.html`, `app/web/dashboard.py`,
  `data/synthetic/pump_piston_table.json`): для УНБТ-950L/L2 (190→130 мм, 7 значений) и
  УНБТ-1180L1/L2 (190→140 мм, 6 значений) добавлен блок «Диаметр поршня и давление»:
  селектор `#piston-diameter-select` (150 мм по умолчанию), сводка `#piston-limit-pressure`
  и `#piston-kp-pressure`, таблица всех диаметров, JSON `#piston-data` и JS-обновление без
  перезагрузки; источник — табл. 1 руководств по эксплуатации УНБТ-950L / УНБТ-1180L1
  (дубль — паспортная спецификация УНБТ-950L, см. `docs/SOURCES.md`); фильтр `pressure` форматирует МПа с запятой. Для
  `charge_pump` (Derrick Premium 250) и `aux_pump` (ШН-150) — «не применимо» без селектора.
  Публичные API-контракты не менялись, query-параметра диаметра нет, пороги графика от
  диаметра не зависят.
- OG/скриншоты: `app/static/og-image.png` переснято 1200×630 (светлая тема, после шага
  демо: 1 `crit` + 4 `ok`, без `unknown`/«Нет данных»); обновлены
  `docs/assets/dashboard-light.png` и `docs/assets/dashboard-dark.png` (1280 px, full page).
- ADR: ADR-027 (справочник диаметров поршня), ADR-028 (гигиена репозитория и главная на
  всю ширину), ADR-029 (OG-изображение и скриншоты).
- Тесты: `tests/test_web.py` T-W28–T-W33 (расширенный текст и легенда, отмена узкой
  колонки, селектор и значения 28/30,6 МПа для УНБТ-950L, справочник УНБТ-1180L1,
  «не применимо» для Derrick/ШН-150, размеры OG и чистые meta).
- Документация: `docs/SPEC.md` (§3.3, §4, §5), `docs/API.md` (UI-маршруты и статика),
  `docs/DATA_DICTIONARY.md` (§11.8), `docs/DECISIONS.md` (ADR-027…029),
  `docs/internal/CHECKLIST_STATUS.md`, `README.md`, `docs/TEST_SCENARIOS.md`, `docs/SOURCES.md` — синхронизированы.
- Проверки: `ruff check .` — All checks passed; `pytest -q --cov=app` — 163 passed,
  покрытие 94,06 %; `python scripts/init_db.py --reset` — `DB initialized and seeded.`;
  браузерная проверка `/` и `/equipment/1` (смена диаметра 140/190 → 32,6/35,7 и
  17,2/18,8 МПа), `/equipment/3` — «не применимо».
- Следующий шаг: коммит `docs: sync Stage 8.6 (landing, warn/crit legend, piston diameter, OG)`
  и проверка CI после push (хэш коммита фиксируется в `git log`).

## Итоговая сводка
- Этапы 0–8.6 и P1-аудит (A-01…A-05) выполнены; MVP закрывает центральный контур
  мониторинга насосного блока (2 буровых УНБТ-950L, 2 питающих Derrick Premium 250,
  1 вспомогательный ШН-150; 13 параметров, 24 регламента).
- 163 автоматических теста, покрытие 94,06 % (порог 75 %); CI: ruff + pytest --cov +
  init_db --reset + docker build/smoke.
- Финальная упаковка (Этап 7): `LICENSE`, `SECURITY.md`, `docs/internal/CHECKLIST_STATUS.md`,
  Docker `HEALTHCHECK`, `/health.background`.
- Stage 8.4: широкий layout, favicon/OG, случайные аварии (0–2 crit), медленный
  симулятор (120 с + кнопка «Следующий шаг»), главная страница, старт в «Норме».
- Stage 8.6: главная на всю ширину с расширенным описанием и блоком «Как читать статусы»,
  интерактивный справочник диаметра поршня и давления КП 50-400 на карточке УНБТ,
  обновлённые OG-изображение (1200×630) и скриншоты, очистка служебных артефактов;
  ADR-001…029.
- Ограничения: Docker локально не запускался, `ruff format` не внедрён, автоматических
  сканеров секретов/доступности и markdownlint в CI нет.
- Живое демо: <https://drilling-monitoring-mvp.onrender.com> (free plan, cold start ~50 с).
- Дальше (фаза 2): Edge/VSAT, offline-синк, PostgreSQL + Alembic, SSO/аудит,
  rate limiting, XES/pm4py, каталог данных/Data Governance на пилоте.
