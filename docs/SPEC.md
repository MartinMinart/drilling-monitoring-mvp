# SPEC — «Цифровая буровая» (техническое задание)

**Статус:** Draft 0.2 · **Язык интерфейсов:** русский · **Источник истины для агентов**

> Если код или задача противоречат этому документу — остановись и спроси.
> Публичные контракты API не менять без обновления `docs/API.md`.

---

## 1. Назначение
MVP веб-приложения для мониторинга насосного блока буровой установки:
цифровые паспорта, регламенты, автоматические задачи, дашборд со светофором.
Данные синтетические. Деплой — Render (Web Service, Blueprint).

## 2. Стек и принципы
- Python 3.12, FastAPI 0.115, Uvicorn 0.34.
- SQLAlchemy 2.0 (`Mapped`, `mapped_column`, `select()`), SQLite.
- Pydantic v2 (`model_config`, `from_attributes=True`).
- Jinja2 3.1 + Starlette (`TemplateResponse(request, "name.html", ctx)`).
- pytest, httpx, ruff. CI: GitHub Actions (`ruff` + `pytest`).
- Render: ФС эфемерная → БД пересоздаётся при старте и засевается синтетикой.
- `DEMO_MODE=true` → фоновый симулятор и кнопки «Сбросить демо» / «Смоделировать аварию».
- Простой `X-API-Key` для POST/PATCH/demo; GET открыты (Swagger для рекрутера).
- Принципы: идемпотентность, логирование, никаких секретов в логах.

## 3. Модель данных (минимум)

### 3.1. Таблицы
- `equipment(id, model, serial_no, install_date, type, rig_id)`
- `passport(id, equipment_id UNIQUE FK, inventory_no, pdf_manual_url)`
- `regulation(id, equipment_type, parameter, unit, warn_min, warn_max, crit_min, crit_max, action, interval_hours)`
- `measurement(id, equipment_id FK, parameter, value, measured_at UTC)` + индекс `(equipment_id, measured_at)`
- `maintenance_task(id, equipment_id FK, parameter, type, status, created_at, closed_at, assigned_to)`
- `users` — в резерве (без авторизации в MVP; см. DECISIONS).

### 3.2. Коды параметров (не кириллица!)
`pressure` (давление, бар), `temperature` (температура подшипников, °C),
`vibration` (вибрация, мм/с), `motor_hours` (наработка, ч).
Справочник русских названий и единиц — в `regulation.unit` и UI.

### 3.3. Пороги (для светофора)
Четыре порога: `warn_min`, `warn_max`, `crit_min`, `crit_max`.
Статус: `ok` (внутри warn), `warn` (между warn и crit), `crit` (за crit).
`is_critical` — в `services/monitoring.py`, **не в модели**.

### 3.4. Дедупликация задач
Одна открытая задача на пару `(equipment_id, parameter)`. При возврате в `ok` —
автозакрытие открытой задачи с комментарием «автозакрытие: параметр в норме».

## 4. API (контракты)
- `GET /health` → `{status, app, version, env, demo_mode}`
- `GET /api/equipment` · `GET /api/equipment/{id}` · `GET /api/equipment/{id}/passport`
- `GET /api/equipment/{id}/measurements?from=&to=&limit=`
- `POST /api/measurements` (X-API-Key) → вызывает `monitoring`
- `GET /api/tasks` · `POST /api/tasks` (X-API-Key) · `PATCH /api/tasks/{id}` (X-API-Key)
- `GET /api/dashboard/status` → светофор по оборудованию
- `POST /api/demo/reset`, `POST /api/demo/accident` (X-API-Key, только DEMO_MODE)

Подробности и примеры — `docs/API.md`.

## 5. Веб-дашборд
- `GET /dashboard` — таблица оборудования, цветовые бейджи, активные задачи.
  HTMX-автообновление блока каждые 5 секунд.
- `GET /equipment/{id}` — карточка: паспорт, история, **график тренда Chart.js (CDN)**,
  кнопка «скачать руководство» (PDF-заглушка из `app/static/manuals/`).
- Кнопки «Сбросить демо» и «Смоделировать аварию» (в DEMO_MODE).

## 6. Демо-режим
- `services/simulator.py`: фоновая задача `asyncio`, шаг 5–10 сек, сценарий:
  норма → рост → авария → возврат в норму → повтор.
- Запуск только при `DEMO_MODE=true` (в `lifespan`).
- `POST /api/demo/reset` — очистить `measurements` и `maintenance_task`, пересеять.
- `POST /api/demo/accident` — записать `crit`-измерение по первому насосу.

## 7. Нефункциональные требования
- 8 ГБ ОЗУ без GPU; полный цикл симуляции — без блокировки event loop.
- Устойчивость: ошибка одного запроса не роняет сервис; логи структурированные.
- Конфиденциальность: данные синтетические; секреты только в `.env`.
- Тесты: pytest; in-memory SQLite (`StaticPool`) + `dependency_overrides[get_db]`.
- Render: `/health` для healthCheck; cold start ~50 сек (free plan) — в README.

## 8. Критерии готовности (DoD)
- [ ] AC1. `/health` → 200; `/docs` открывается; `/dashboard` рендерится.
- [ ] AC2. Автосед: при пустой БД загружаются оборудование, регламенты, сценарий.
- [ ] AC3. `GET /api/equipment` и `/api/equipment/{id}/measurements` работают.
- [ ] AC4. `POST /api/measurements` с `crit` создаёт **одну** задачу; повтор не плодит дубль.
- [ ] AC5. Возврат в норму → задача автозакрывается.
- [ ] AC6. Дашборд показывает цвета и обновляется без перезагрузки.
- [ ] AC7. DEMO_MODE: статусы меняются сами; кнопки «авария» и «сброс» работают.
- [ ] AC8. `pytest -v` и `ruff check .` зелёные в CI.
- [ ] AC9. Живая ссылка на Render открывается; README работает «с нуля».

## 9. Открытые вопросы
См. `docs/BRD.md`, раздел 3.4.
