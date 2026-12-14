# План работ (этапы с проверками)

**Правило:** один этап = один коммит/PR. После этапа — тесты, обновление
`PROGRESS.md`, остановка до подтверждения.

## Этап 0. Skeleton + готовность к Render — ВЫПОЛНЕНО
- `app/main.py` (`/health`, `/`, `/dashboard`), `config.py`, `base.html`,
  `placeholder.html`, `style.css`.
- `Dockerfile`, `render.yaml`, `.gitignore`, `.env.example`, CI (`ruff` + `pytest`).
- **Проверка:** `ruff`, `pytest` (3 passed), `/health` → 200. ✔

## Этап 1. Документация (полный объём)
- `CONTEXT`, `INTERVIEW_PROTOCOL`, `BRD`, `SPEC`, `USER_STORIES`, `USE_CASES`,
  `TEST_SCENARIOS`, `API`, `DIAGRAMS`, `DECISIONS`, `PLAN`, `PROGRESS`.
- **Проверка:** документы согласованы; `SPEC` содержит модель данных и контракты API.

## Этап 2. Модели + БД + автосед
- SQLAlchemy 2.0: `Equipment`, `DigitalPassport`, `Measurement` (`measured_at`,
  индекс), `Regulation` (4 порога + unit), `MaintenanceTask`.
- `lifespan`: create_all + автосед из `data/synthetic/`.
- `scripts/init_db.py`.
- **Проверка:** `uvicorn`, `GET /api/equipment` возвращает насосы.

## Этап 3. API + тесты
- Роутеры: equipment, measurements, tasks, status, demo; `deps.py` (get_db, API key).
- Pydantic-схемы; `docs/API.md` синхронизирован.
- `tests/conftest.py` (in-memory SQLite + StaticPool + dependency_overrides).
- **Проверка:** `pytest -v` зелёный; Swagger и Postman проходят сценарии.

## Этап 4. Мониторинг: пороги, дедупликация, автозакрытие
- `services/monitoring.py`: `classify_status`, `check_regulations`.
- Одна открытая задача на пару; автозакрытие при `ok`.
- **Проверка:** `test_monitoring.py` (T-MON1..3).

## Этап 5. Дашборд: HTMX + график тренда
- `GET /dashboard` (таблица, бейджи, задачи), HTMX-обновление 5 с.
- `GET /equipment/{id}` — паспорт, история, Chart.js (CDN), кнопка PDF.
- **Проверка:** в браузере видно смену статуса и график.

## Этап 6. Демо-режим
- `services/simulator.py` (asyncio, сценарий), `POST /api/demo/reset|accident`.
- **Проверка:** на Render статусы меняются сами; кнопки работают.

## Этап 7. Упаковка и портфолио
- `README.md` (ссылка, GIF, Mermaid-архитектура, cold start, быстрый старт).
- `docs/CODE_TOUR.md`, `docs/PROGRESS.md`, CI-бейдж, `docker compose up`.
- **Проверка:** клон в чистую папку поднимается по README за 5 минут.