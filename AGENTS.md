# AGENTS.md — «Цифровая буровая» (drilling-monitoring-mvp)

## Проект
MVP веб-приложения для мониторинга насосного оборудования буровой установки.
Предметная область: нефтегаз (насосный блок). Данные — только синтетические.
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
- data/demo.db руками не править — только через scripts/init_db.py или автосед.
- Предметная область — буровая (не менять на металлургию/другое).

## Подводные камни (проверять в каждом PR)
- SQLAlchemy 2.0, не legacy 1.x.
- Pydantic v2: не .dict()/orm_mode.
- Jinja2: request первым аргументом TemplateResponse.
- Render: ФС эфемерная → автосед при старте + DEMO_MODE.
- Параметры — коды (pressure, temperature, vibration, motor_hours), не кириллица.
- Дедупликация задач: одна открытая на (equipment_id, parameter); автозакрытие при норме.
- is_critical — в services/monitoring.py, не в модели.
- Порогов четыре: warn_min/warn_max/crit_min/crit_max + unit.

## Проверка перед коммитом
- ruff check . → без ошибок
- pytest -v → зелёный
- uvicorn app.main:app --reload → /health, /docs, /dashboard отвечают

## Структура
app/ (main, config, database, models, schemas, api, services, web, templates, static)
docs/ (CONTEXT, INTERVIEW_PROTOCOL, BRD, SPEC, USER_STORIES, USE_CASES,
       TEST_SCENARIOS, API, DIAGRAMS, PLAN, DECISIONS, PROGRESS, CODE_TOUR)
data/synthetic/ (equipment.json, regulations.json, measurements_scenario.json)
scripts/ (init_db.py, simulate_dynamics.py)
tests/ (conftest.py, test_models.py, test_api.py, test_monitoring.py, test_simulator.py)

## Готово, когда
Все этапы docs/PLAN.md пройдены, тесты зелёные, README работает «с нуля»,
живая ссылка на Render открывается.