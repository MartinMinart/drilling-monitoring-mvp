# План работ (этапы с проверками)

**Правило:** один этап = один коммит/PR. После этапа — тесты, обновление
`PROGRESS.md`, остановка до подтверждения.

## Этап 0. Skeleton + готовность к Render — ВЫПОЛНЕНО
- `app/main.py` (`/health`, `/`, `/dashboard`), `config.py`, `base.html`,
  `placeholder.html`, `style.css`.
- `Dockerfile`, `render.yaml`, `.gitignore`, `.env.example`, CI (`ruff` + `pytest`).
- **Проверка:** `ruff`, `pytest` (3 passed), `/health` → 200. ✔

## Этап 1. Документация (полный объём) — ВЫПОЛНЕНО
- `CONTEXT`, `INTERVIEW_PROTOCOL`, `BRD`, `SPEC`, `USER_STORIES`, `USE_CASES`,
  `TEST_SCENARIOS`, `API`, `DIAGRAMS`, `DECISIONS`, `PLAN`, `PROGRESS`,
  `CODE_TOUR`, `CHEATSHEET_THEORY`, `GLOSSARY`.
- **Проверка:** документы согласованы; `SPEC` содержит модель данных и контракты API. ✔

## Этап 2. Модели + БД + автосед — ВЫПОЛНЕНО
- `rig`, `equipment`, `passport`, `maintenance_history`, `regulation`,
  `measurement` (индекс), `maintenance_task` (priority, comment, closed_reason).
- Статусы задач — коды; пороги warn/crit (min nullable); retention.
- `lifespan`: create_all + автосед; `scripts/init_db.py`.
- **Проверка:** `uvicorn`, `GET /api/equipment` возвращает насосы (если роутер уже
  минимально добавлен) или проверка через `python scripts/init_db.py` + SQLite Viewer.

## Этап 3. API + тесты — ВЫПОЛНЕНО
- Роутеры: equipment, measurements, tasks, status, demo; `deps.py` (get_db, API key).
- `GET /api/equipment/{id}/measurements?from&to&limit` (alias для `from`).
- Pydantic-схемы; `docs/API.md` синхронизирован.
- `tests/conftest.py` (in-memory SQLite + StaticPool + dependency_overrides).
- **Проверка:** `pytest -v` зелёный; Swagger и Postman проходят сценарии.

## Этап 4. Мониторинг: пороги, дедупликация, эскалация, автозакрытие — ВЫПОЛНЕНО
- `services/monitoring.py`: `classify_status` (ok/warn/crit/unknown),
  `check_regulations` (дедуп, эскалация warn→crit, автозакрытие после K ok).
- **Проверка:** `test_monitoring.py` (T-MON1..4: дубль, эскалация, автозакрытие, гистерезис).

## Этап 5. Дашборд: HTMX + график тренда — ВЫПОЛНЕНО
- `GET /dashboard` (таблица, бейджи, задачи), HTMX-обновление 5 с (`/dashboard/table`).
- `GET /equipment/{id}` — паспорт, история, Chart.js (CDN, фикс. версия + SRI), кнопка PDF.
- UI-кнопки демо: `POST /dashboard/demo/accident|reset` (cooldown 10 с).
- **Проверка:** в браузере видно смену статуса и график.

## Этап 6. Демо-режим — ВЫПОЛНЕНО
- `services/simulator.py` (asyncio, `asyncio.to_thread(step)`, сценарий),
  `scripts/simulate_dynamics.py` (CLI-обёртка), `POST /api/demo/reset|accident`.
- **Проверка:** на Render статусы меняются сами; кнопки работают.

### Этап 6.5a. Стабилизация: холодный старт, гигиена, фиксы UI/API — ВЫПОЛНЕНО
- Автосед измерений при холодном старте, stale-restart, `demo_stale_seconds=300`,
  N+1 устранён, UI-фиксы.

### Этап 6.5b. HMI-редизайн, темы, журнал событий — ВЫПОЛНЕНО
- Светлая/тёмная темы, HMI-палитра, журнал событий, `/dashboard/events`
  (исправлен в 6.5b-fix).

### Этап 6.6a–c. Документы в стиле корпоративного ФТТ — ВЫПОЛНЕНО
- 6.6a: `docs/INITIATIVE_CARD.md`; 6.6b: расширение `docs/SPEC.md` разделами ФТТ;
- 6.6c: `docs/TEST_SCENARIOS.md` как ПМИ.

## Этап 7. Упаковка, устойчивость и quality gates — ВЫПОЛНЕНО
- `README.md`: живое демо, cold start ~50 с и `DEMO_MODE`, позиционирование,
  скриншоты light/dark, Mermaid-архитектура, один блок быстрого старта, решения
  со ссылкой на ADR, «Что дальше», ссылки на `INITIATIVE_CARD` и `SPEC`.
- `docs/CODE_TOUR.md`: актуальная структура, «Как читать проект за 10 минут»,
  ключевые решения и что объяснять на собеседовании.
- Устойчивость: `PRAGMA busy_timeout=5000`, ретраи `database is locked`
  (`services/resilience.py`), батчевый retention + индекс по `measured_at`,
  интервалы в `Settings`, тесты lifespan/фоновых задач (`tests/test_lifespan.py`).
- Quality gates: coverage в `pyproject.toml` (порог 75 %), `pytest-cov` в CI,
  `.pre-commit-config.yaml`, `.github/dependabot.yml`, пагинация `/api/tasks` и
  `/api/equipment`, ADR-017..020.
- `docker-compose.yml` (Docker в окружении отсутствовал — проверена конфигурация).
- Финальная упаковка (2026-12-18): `/health.background`, Docker `HEALTHCHECK` и CI-job
  `docker build` + smoke, `LICENSE`/`SECURITY.md`, `docs/internal/CHECKLIST_STATUS.md`,
  актуализированы README/CODE_TOUR/CHECKLIST; повторные проверки — см. `PROGRESS.md`.
- **Проверка:** `ruff`, `pytest --cov` (105 passed, ~95 %), `init_db --reset`,
  uvicorn smoke (`/health`, `/dashboard`, `/dashboard/events`, `/equipment/1`,
  `/api/process/summary`, `/api/process/export.csv`); клон по README. ✔

## Этап 8. Process mining + P0/P1-правки аудита — ВЫПОЛНЕНО
- Event log `task_event` (created, assigned, in_progress, done, closed, cancelled,
  escalated_warn_to_crit, auto_closed); запись из monitoring и PATCH/POST задач.
- `app/services/process_analytics.py`: MTTR (медиана), доля автозакрытий, эскалации,
  просроченные, карта переходов; CSV-экспорт event log (XES — фаза 2).
- API: `GET /api/process/summary`, `GET /api/process/export.csv`.
- Дашборд: карточка «Процесс ТО» и HTMX-фрагмент `GET /dashboard/process`.
- P0/P1: Dockerfile (`COPY data ./data`), логирование `LOG_LEVEL`/stdout,
  гигиена (.bak, .gitignore, .markdownlint.json), sync /health и /, чистка зависимостей.
- **Проверка:** `ruff`, `pytest` (T-P1..T-P10), `init_db --reset`, uvicorn smoke,
  `/api/process/summary`, `/api/process/export.csv`, INFO-логи в stdout.

## Этап 8.1. Реалистичная история измерений и PDF-руководства — ВЫПОЛНЕНО
- Почасовая история за 30 дней (5 единиц, 43 ряда, 30 960 точек), монотонные
  `motor_hours` по `serial_no`, PDF-руководства (3 файла), `?period=day|week|month`,
  retention 720 ч в `DEMO_MODE` (ADR-021).
- **Проверка:** см. `PROGRESS.md` (Этап 8.1).

## Этапы 8.2–8.3. Process mining spec, Data Governance и состав блока — ВЫПОЛНЕНО
- `PROCESS_MINING_SPEC`, `PROJECT_PASSPORT`, пакет Data Governance (DQ, словарь, lineage,
  контракт, RACI, AS-IS/TO-BE, ROI), ADR-022..026.
- Состав блока уточнён: 2× УНБТ-950L (`mud_pump`), 2× Derrick Premium 250 (`charge_pump`),
  1× ШН-150 (`aux_pump`); 13 параметров, 24 регламента, документы оборудования — см. `docs/SOURCES.md`.
- **Проверка:** см. `PROGRESS.md` (Этапы 8.2, 8.2b, 8.3).

## Этап 8.4. Широкий layout, favicon/OG, случайные аварии, медленный симулятор и главная — ВЫПОЛНЕНО
- `.container` 1400/1500 px, favicon.svg и og-image.png, Open Graph/Twitter в `base.html`.
- Главная `/` с описанием блока и блоком «Что посмотреть»; `/docs` и `/health` без изменений.
- Симулятор: 0–2 случайных crit на шаг (seed 42), первый шаг — `ok`, периодический обрыв
  связи (`unknown`), интервал 120 с, ручная кнопка «Следующий шаг» (cooldown 10 с).
- **Проверка:** `ruff`, `pytest` (126 passed, coverage 93.66 %), `init_db --reset`,
  uvicorn smoke `/`, `/dashboard`, `/equipment/1`, `/static/favicon.svg`,
  `/static/og-image.png`; см. `PROGRESS.md` (Этап 8.4). ✔
