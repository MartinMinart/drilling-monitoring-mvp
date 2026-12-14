# SPEC — «Цифровая буровая» (техническое задание)

**Статус:** Draft 0.3 · **Язык интерфейсов:** русский · **Источник истины для агентов**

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
- Простой `X-API-Key` для POST/PATCH/api-demo; GET открыты (Swagger для рекрутера).
- **Эндпоинты синхронные (`def`)** — SQLAlchemy-сессия синхронная; FastAPI сам
  запустит их в пуле потоков. В async-функциях (симулятор) вызывать синхронный шаг
  через `await asyncio.to_thread(step)`.
- **Один воркер** (`--workers 1`) — иначе запустится несколько симуляторов.
- SQLite: `check_same_thread=False`; для файловой БД `PRAGMA journal_mode=WAL`;
  в тестах `StaticPool`; на каждый шаг симулятора — своя сессия.
- Retention: измерения старше `RETENTION_HOURS` (env, default 72) удаляются
  фоновой задачей; график читает последние `~60` точек.
- Ключ API сравнивать через `secrets.compare_digest`.
- CDN (HTMX, Chart.js) — фиксированные версии + SRI-хэши.

## 3. Модель данных (минимум)

### 3.1. Таблицы
- `rig(id, name)` — буровая установка.
- `equipment(id, model, serial_no, install_date, type, rig_id FK, site)` — единица оборудования.
  Поле `site` (строка) — дублирует название площадки для отчётности; `rig_id` — FK на `rig`.
- `passport(id, equipment_id UNIQUE FK, inventory_no, pdf_manual_url)`
- `maintenance_history(id, equipment_id FK, date, type, comment)` — история ТО для паспорта.
- `regulation(id, equipment_type, parameter, unit, warn_min, warn_max, crit_min, crit_max, action, interval_hours)`
  Пороги `min` **nullable** (для счётчиков вроде `motor_hours` только max).
- `measurement(id, equipment_id FK, parameter, value, measured_at UTC)` + индекс `(equipment_id, measured_at)`
- `maintenance_task(id, equipment_id FK, parameter, type, priority, status, comment, closed_reason, created_at, closed_at)`
  - `priority` ∈ `{planned, urgent}`.
  - `status` ∈ `{created, assigned, in_progress, done, closed, cancelled}` (коды латиницей;
    русские подписи — только в UI).
  - `comment`, `closed_reason` ∈ `{auto_ok, manual, cancelled, stale_restart}`;
    `stale_restart` — открытая задача закрыта при рестарте как `cancelled`,
    потому что её последнее измерение устарело (см. ADR-013).

`users` **не входит в MVP** (см. ADR-004). Модель не создавать.

### 3.2. Коды параметров (не кириллица!)
`pressure` (давление, бар), `temperature` (температура подшипников, °C),
`vibration` (вибрация, мм/с), `motor_hours` (наработка, ч).
Справочник русских названий и единиц — в `regulation.unit` и UI.

### 3.3. Пороги и статусы
Четыре порога: `warn_min`, `warn_max`, `crit_min`, `crit_max` (min может быть `null`).
Статус параметра: `ok` (внутри warn), `warn` (между warn и crit), `crit` (за crit).
Статус оборудования = **худший** из последних значений по каждому параметру.
Если по параметру нет измерения дольше `STALE_SECONDS` (env, default 60) → `unknown`.
Светофор: `ok / warn / crit / unknown`.
`is_critical` — в `services/monitoring.py`, **не в модели**.

### 3.4. Дедупликация, эскалация, автозакрытие
- Одна **открытая** задача на пару `(equipment_id, parameter)`.
- `warn` → задача `priority=planned`; `crit` → `priority=urgent`.
- Если открытая задача `planned`, а пришёл `crit` → **эскалация** (`priority = urgent`),
  новая задача не создаётся.
- Автозакрытие: после **K подряд** значений `ok` (`AUTO_CLOSE_K`, env, default 3)
  задача переходит в `closed`, `closed_at`, `closed_reason="auto_ok"`.
- Из любого открытого статуса допустим переход в `closed` при автозакрытии
  (не считать это нарушением машины состояний).

## 4. API (контракты)
- `GET /health` → `{status, app, version, env, demo_mode}`
- `GET /api/equipment` · `GET /api/equipment/{id}` · `GET /api/equipment/{id}/passport`
- `GET /api/equipment/{id}/measurements?from=&to=&limit=` (в Python — `Query(alias="from")`,
  переменная `start`; `from`/`to` в ISO, `limit` default 60, max 500)
- `POST /api/measurements` (X-API-Key) → вызывает `monitoring`; `measured_at` опционален,
  значения из будущего → `422`
- `GET /api/tasks?status=` · `POST /api/tasks` (X-API-Key) · `PATCH /api/tasks/{id}` (X-API-Key)
  Статусы в API — коды (`created`, `assigned`, ...).
- `GET /api/dashboard/status` → светофор (`ok/warn/crit/unknown`)
- `POST /api/demo/reset`, `POST /api/demo/accident` (X-API-Key, только DEMO_MODE)

UI-маршруты (без ключа, HTMX, для дашборда):
- `POST /dashboard/demo/accident` — глобальный cooldown 10 с
- `POST /dashboard/demo/reset` — глобальный cooldown 10 с
- `GET /dashboard/table` — HTML-фрагмент таблицы для HTMX (обновление каждые 5 с)

Подробности и примеры — `docs/API.md`.

## 5. Веб-дашборд
- `GET /dashboard` — таблица оборудования, цветовые бейджи, активные задачи.
  HTMX-автообновление блока каждые 5 секунд.
- `GET /equipment/{id}` — карточка: паспорт, история, **график тренда Chart.js (CDN, фикс. версия + SRI)**,
  кнопка «скачать руководство» (PDF-заглушка из `app/static/manuals/`).
- Кнопки «Сбросить демо» и «Смоделировать аварию» — через UI-маршруты (без ключа),
  с глобальным cooldown 10 с.

## 6. Демо-режим
- `services/simulator.py`: фоновая задача `asyncio`, шаг 5–10 сек через
  `await asyncio.to_thread(step)`, сценарий: норма → рост → авария → возврат → повтор.
- `motor_hours` растёт монотонно, пишется редко (раз в N шагов).
- Запуск только при `DEMO_MODE=true` (в `lifespan`).
- `POST /api/demo/reset` — очистить `measurements`, `maintenance_task`, `maintenance_history`
  и пересеять. `POST /api/demo/accident` — записать `crit`-измерение по первому насосу.
- `scripts/simulate_dynamics.py` — тонкая CLI-обёртка над `services/simulator.py`
  для локальной отладки (на Render не используется).

## 7. Нефункциональные требования
- Лимиты Render free: **один процесс, ~512 МБ RAM**, без GPU.
- Полный цикл симуляции не блокирует event loop (`asyncio.to_thread`).
- Устойчивость: ошибка одного запроса не роняет сервис; логи структурированные.
- Конфиденциальность: данные синтетические; секреты только в `.env`; не логировать.
- Тесты: pytest; in-memory SQLite (`StaticPool`) + `dependency_overrides[get_db]`.
- Render: `/health` для healthCheck; cold start ~50 сек (free plan) — в README.

## 8. Критерии готовности (DoD)
- [ ] AC1. `/health` → 200; `/docs` открывается; `/dashboard` рендерится.
- [ ] AC2. Автосед: при пустой БД загружаются `rig`, оборудование, паспорта,
      история, регламенты.
- [ ] AC3. `GET /api/equipment` и `/api/equipment/{id}/measurements?from&to&limit` работают.
- [ ] AC4. `POST /api/measurements` с `crit` создаёт **одну** задачу `urgent`; повтор не плодит дубль.
- [ ] AC5. `warn` → задача `planned`; `warn → crit` → эскалация до `urgent`.
- [ ] AC6. После K подряд `ok` задача автозакрывается (`closed`, `closed_reason="auto_ok"`).
- [ ] AC7. Нет измерений дольше `STALE_SECONDS` → статус `unknown`.
- [ ] AC8. Дашборд показывает цвета и обновляется без перезагрузки.
- [ ] AC9. DEMO_MODE: статусы меняются сами; UI-кнопки «авария» и «сброс» работают (cooldown 10 с).
- [ ] AC10. `pytest -v` и `ruff check .` зелёные в CI.
- [ ] AC11. Живая ссылка на Render открывается; README работает «с нуля».

## 9. Открытые вопросы
См. `docs/BRD.md`, раздел 3.4.