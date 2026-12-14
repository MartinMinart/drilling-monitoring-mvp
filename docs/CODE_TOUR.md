# CODE_TOUR — что где лежит и почему

Одна страница для собеседования/ревью: как устроен проект и что объяснять.

## Структура
- `app/main.py` — точка входа FastAPI: `/health`, `/`, `/dashboard`, подключение роутеров,
  `lifespan` (автосед + фоновый симулятор в DEMO_MODE).
- `app/config.py` — настройки из `.env` (pydantic-settings).
- `app/database.py` — engine, SessionLocal, get_db.
- `app/models/` — SQLAlchemy 2.0 модели: Equipment, DigitalPassport, Measurement,
  Regulation (4 порога + unit), MaintenanceTask.
- `app/schemas/` — Pydantic v2 схемы для API.
- `app/api/` — роутеры: equipment, measurements, tasks, status, demo; deps (get_db, API key).
- `app/services/monitoring.py` — classify_status, check_regulations (дедуп + автозакрытие).
- `app/services/simulator.py` — фоновый сценарий для DEMO_MODE.
- `app/services/seed.py` — загрузка синтетики из `data/synthetic/`.
- `app/web/dashboard.py` — HTML-дашборд (Jinja2 + HTMX) и страница оборудования (Chart.js).
- `app/templates/` — base, dashboard, equipment.
- `app/static/` — style.css, manuals/ (PDF-заглушки).
- `data/synthetic/` — equipment.json, regulations.json, measurements_scenario.json.
- `scripts/init_db.py`, `scripts/simulate_dynamics.py` — локальные утилиты.
- `tests/` — conftest (in-memory SQLite + StaticPool), test_models, test_api,
  test_monitoring, test_simulator.

## Ключевые решения (объяснять на собеседовании)
1. **Почему SQLite и автосед:** бесплатный Render теряет ФС; БД пересоздаётся при старте.
2. **Почему симулятор в lifespan:** отдельный скрипт на Render не запустить.
3. **Почему 4 порога:** три цвета светофора требуют warn_min/max и crit_min/max.
4. **Почему коды параметров латиницей:** кириллица в API хрупка; справочник единиц.
5. **Почему дедупликация задач:** проверка на каждом измерении иначе плодит дубли;
   автозакрытие при возврате в норму.
6. **Почему is_critical в сервисе, а не в модели:** статус зависит от последних измерений
   и регламентов, а не от самого объекта.
7. **Почему X-API-Key:** публичное демо, GET открыты для Swagger, POST защищены.

## Что проверять перед коммитом
- `ruff check .`
- `pytest -v`
- `uvicorn app.main:app --reload` → `/health`, `/docs`, `/dashboard`