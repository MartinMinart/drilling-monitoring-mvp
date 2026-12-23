# AGENTS.md — «Цифровая буровая» (drilling-monitoring-mvp)

## Проект
MVP веб-приложения для мониторинга насосного оборудования буровой установки.
Предметная область: нефтегаз (буровые насосы НБТ/УНБТ). Данные — только синтетические.
Деплой: Render Web Service (Blueprint). Локально: Windows 11, Python 3.12.

## Источник истины
- docs/SPEC.md — требования, модель данных, контракты API.
- docs/API.md — эндпоинты и примеры.
Если код расходится со SPEC — остановись и спроси. Публичные контракты API
не менять без обновления docs/API.md.

## Стек и версии (зафиксировано)
- Python 3.12, FastAPI 0.115, Uvicorn 0.34
- SQLAlchemy 2.0 (Mapped[], mapped_column, select()), SQLite
- Pydantic v2 (model_config, from_attributes=True)
- Jinja2 3.1 + Starlette (TemplateResponse(request, "name.html", ctx))
- pytest, httpx, ruff

## Правила работы
- Один этап из docs/PLAN.md = один коммит/PR. После этапа: тесты, PROGRESS.md, стоп.
- Новые зависимости — только с записью в docs/DECISIONS.md.
- Секреты только в .env; не логировать; .env и *.db в .gitignore.
- data/demo.db руками не править — только через scripts/init_db.py или автосед;
  `python scripts/init_db.py --reset` — штатный способ пересоздать схему после правок моделей.
- Предметная область — буровая (насосы НБТ/УНБТ), не менять на металлургию/другое.

## Подводные камни (проверять в каждом PR)
- SQLAlchemy 2.0, не legacy 1.x.
- Pydantic v2: не .dict()/orm_mode.
- Jinja2: request первым аргументом TemplateResponse.
- Render: ФС эфемерная → автосед при старте + DEMO_MODE.
- Параметры — коды (13: pressure_discharge, pressure_inlet, temperature_mud,
  temperature_bearing, temperature_reducer, vibration, stroke_rate,
  compensator_pressure, lube_pressure, level_doliv, current_motor, power_kw,
  motor_hours), не кириллица.
- Статусы задач — коды (created, assigned, in_progress, done, closed, cancelled);
  русские подписи только в UI.
- Дедупликация: одна открытая задача на (equipment_id, parameter);
  warn → planned, crit → urgent; warn→crit = эскалация, не дубль;
  автозакрытие после K подряд ok (AUTO_CLOSE_K, default 3).
- is_critical — в services/monitoring.py, не в модели.
- Порогов четыре: warn_min/warn_max/crit_min/crit_max (min nullable) + unit.
- Эндпоинты синхронные (`def`), не `async def`, из-за синхронной SQLAlchemy-сессии.
- Симулятор: `await asyncio.to_thread(step)`; `--workers 1`.
- SQLite: `check_same_thread=False`, `PRAGMA journal_mode=WAL`, `StaticPool` в тестах.
- Retention: удалять измерения старше RETENTION_HOURS (default 72).
- `from` в query — `Query(alias="from")`, в коде переменная `start`.
- Ключ API: `secrets.compare_digest`; в render.yaml `sync: false`.
- CDN HTMX/Chart.js: фиксированные версии + SRI.

## Проверка перед коммитом
- ruff check . → без ошибок
- pytest -v → зелёный
- python scripts/init_db.py → "DB initialized and seeded."
  (после правок моделей — `python scripts/init_db.py --reset`)
- uvicorn app.main:app --reload → /health, /docs, /dashboard отвечают

## Структура
app/ (main, config, database, models, schemas, api, services, web, templates, static)
docs/ (CONTEXT, INTERVIEW_PROTOCOL, BRD, SPEC, USER_STORIES, USE_CASES,
       TEST_SCENARIOS, API, DIAGRAMS, PLAN, DECISIONS, PROGRESS, CODE_TOUR,
       CHEATSHEET_THEORY, GLOSSARY, SOURCES — источники данных; локальные
       docs/equipment/ в публичный репозиторий не включаются)
data/synthetic/ (rig.json, equipment.json, regulations.json, maintenance_history.json,
                 measurements_scenario.json, measurements_history.json)
scripts/ (init_db.py, simulate_dynamics.py, generate_history.py, generate_manuals.py)
tests/ (conftest.py, test_models.py, test_api.py, test_monitoring.py, test_simulator.py,
        test_seed.py, test_web.py, test_process.py, test_retention.py, test_db.py)

## Готово, когда
Все этапы docs/PLAN.md пройдены, тесты зелёные, README работает «с нуля», живая ссылка на Render открывается.

## Начало сессии (для нового агента/харнеса)
1. Прочитай AGENTS.md, docs/internal/PROGRESS.md, docs/PLAN.md, docs/SPEC.md.
2. Ответь кратко: текущий этап, что сделано, что дальше, какие проверки.
3. Ничего не меняй до подтверждения.