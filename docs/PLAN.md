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

## Этап 7. Упаковка и портфолио — [план]
- `README.md` (ссылка, GIF, Mermaid-архитектура, cold start, быстрый старт, «Адаптация»).
- `docs/CODE_TOUR.md`, `docs/PROGRESS.md`, CI-бейдж, `docker-compose.yml` (добавить).
- **Проверка:** клон в чистую папку поднимается по README за 5 минут.

## Этап 8. Process mining + P0/P1-правки аудита — В РАБОТЕ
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