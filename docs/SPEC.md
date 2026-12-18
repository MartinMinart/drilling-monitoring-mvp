# SPEC — «Цифровая буровая» (техническое задание)

**Статус:** Draft 0.3 · **Язык интерфейсов:** русский · **Источник истины для агентов**

**Оформлено по шаблону корпоративного ФТТ** (структура разделов, глоссарий, ПМИ, этапы ЖЦ).
**Карточка инициативы:** [docs/INITIATIVE_CARD.md](INITIATIVE_CARD.md).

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
- `equipment(id, model, serial_no, install_date, type, role, rig_id FK, site)` — единица оборудования.
  `type` ∈ `{mud_pump, charge_pump, aux_pump}`; `role` (`main/charge/aux`, nullable) — роль в блоке.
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
13 кодов в `ParameterCode` (`app/schemas/common.py`):
- буровой насос (`mud_pump`, УНБТ-950L): `pressure_discharge` (давление нагнетания, МПа),
  `pressure_inlet` (давление на входе, МПа), `temperature_mud` (температура раствора, °C),
  `temperature_bearing` (температура подшипников, °C), `temperature_reducer`
  (температура редуктора, °C), `vibration` (вибрация, мм/с), `stroke_rate`
  (частота ходов, ход/мин), `compensator_pressure` (пневмокомпенсатор, МПа),
  `lube_pressure` (давление смазки, МПа), `level_doliv` (уровень долива, %),
  `current_motor` (ток привода, А), `power_kw` (мощность, кВт), `motor_hours` (наработка, ч) — 13;
- питающий насос (`charge_pump`, Derrick Premium 250 / ГШН DE 250): `pressure_discharge`,
  `temperature_bearing`, `vibration`, `motor_hours`, `current_motor`, `power_kw` — 6;
- вспомогательный насос (`aux_pump`, ШН-150): `pressure_discharge`, `temperature_bearing`,
  `vibration`, `motor_hours`, `current_motor` — 5.

Всего 24 регламента (13 + 6 + 5); `regulation.equipment_type` ∈
`{mud_pump, charge_pump, aux_pump}` и совпадает с `equipment.type`.
Справочник русских названий и единиц — `app/web/labels.py` (`PARAMETER_LABELS`,
`PARAMETER_ORDER`) и `regulation.unit`; в дашборде — JSON `#parameter-meta`.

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
- `GET /dashboard` — таблица оборудования (модель, тип/роль, серийный номер, площадка,
  статус, критичные параметры), цветовые бейджи, активные задачи.
  HTMX-автообновление блока каждые 5 секунд.
- `GET /equipment/{id}` — карточка: паспорт, тип/роль, история, **график тренда
  Chart.js (CDN, фикс. версия + SRI)** с селектором параметра и подсказкой о порогах
  (включая зависимость давления от диаметра поршня), кнопка «скачать руководство»
  (PDF-заглушка из `app/static/manuals/`).
- Кнопки «Сбросить демо» и «Смоделировать аварию» — через UI-маршруты (без ключа),
  с глобальным cooldown 10 с.

## 6. Демо-режим
- `services/simulator.py`: фоновая задача `asyncio`, шаг 5–10 сек через
  `await asyncio.to_thread(step)`; многоблочный сценарий из
  `data/synthetic/measurements_scenario.json` (6 шагов: `ok, ok, warn, warn, crit,
  recovery`) по всем 5 единицам и 43 парам «единица × параметр» (формат
  `steps[].values[serial][parameter]`), на последнем шаге — норма для всех.
- `motor_hours` растёт монотонно для каждой единицы (словарь `motor_hours` по
  `serial_no`), пишется редко (раз в N шагов); записываются измерения всех единиц
  и всех параметров их типа.
- Запуск только при `DEMO_MODE=true` (в `lifespan`).
- `POST /api/demo/reset` — очистить `measurements`, `maintenance_task`, `maintenance_history`
  и пересеять. `POST /api/demo/accident` — записать `crit`-измерение по первой
  единице и параметру её регламента (`pressure_discharge` → `pressure` → первый
  регламент типа).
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

---

## 10. Функционально-технические требования (ФТТ)

> Разделы 4.1–4.14 и 6 ниже пронумерованы по шаблону корпоративного ФТТ и
> дополняют существующие разделы 1–9, не переписывая их. Нумерация шаблона
> сохранена, чтобы карточка инициативы и SPEC ссылались на одни и те же пункты.

### 4.1. Общие требования к архитектуре (ФТТ)

- Центральный контур: FastAPI 0.115, SQLAlchemy 2.0, SQLite, Jinja2 3.1 + HTMX.
- Синхронные эндпоинты (`def`) и одна синхронная сессия SQLAlchemy на запрос.
- Edge-агрегаты, VSAT-транспорт и offline-синхронизация планшета — **фаза 2**
  (см. ADR-012 в [docs/DECISIONS.md](DECISIONS.md)).
- Компонентная схема и потоки данных — в [docs/DIAGRAMS.md](DIAGRAMS.md).

### 4.2. Доступность, непрерывность и производительность (ФТТ)

- Render free: один процесс, около 512 МБ RAM; cold start около 50 секунд.
- Retention измерений — 72 часа (`RETENTION_HOURS`, env).
- Запросы дашборда оптимизированы: N+1 устранён через `latest_measurements`.
- Свежесть данных: `STALE_SECONDS=60`; в `DEMO_MODE` эффективный порог — 300 секунд
  (ADR-013).
- HTMX-фрагменты обновляются без полной перезагрузки страницы.

### 4.3. Отказоустойчивость и непрерывность (ФТТ)

- Автосед при старте: пустая БД заполняется синтетикой в `lifespan` (ADR-002).
- Осиротевшие открытые задачи закрываются при рестарте с `closed_reason="stale_restart"`
  (ADR-013).
- Идемпотентность: повторное измерение не создаёт дубль задачи; дедупликация по
  `(equipment_id, parameter)`.
- Ошибка одного запроса не роняет сервис; healthCheck — `GET /health`.

### 4.4. Безопасность (ФТТ)

- Изменяющие API-запросы защищены заголовком `X-API-Key`; сравнение через
  `secrets.compare_digest` (ADR-004).
- Секреты хранятся только в `.env`; в логи не попадают.
- GET-эндпоинты открыты для демонстрации и Swagger.
- SSO, роли и аудит — **фаза 2**; ИБ-контекст Заказчика (Методика оценки ИБ,
  Стандарт СЗИ) зафиксирован в [docs/INITIATIVE_CARD.md](INITIATIVE_CARD.md).

### 4.5. Внутренний контроль (ФТТ)

- Журнал событий: `GET /dashboard/events` и блок на дашборде; события задач и
  критические измерения.
- Запрет дублей: одна открытая задача на пару `(equipment_id, parameter)`.
- Автозакрытие после K подряд `ok` (`AUTO_CLOSE_K`, default 3).
- Трассируемость: `created_at`, `closed_at`, `closed_reason`, event log.

### 4.6. Автоматизация (ФТТ)

#### 4.6.1. Пользовательские требования

Роли: бурильщик, слесарь КИПиА, инженер по надёжности, главный механик,
инженер ПТО. Сценарии и пользовательские истории — в
[docs/USER_STORIES.md](USER_STORIES.md) и [docs/USE_CASES.md](USE_CASES.md).

#### 4.6.2. Функциональные требования

- **FR-01. Оборудование.** Справочник буровых установок и оборудования насосного
  блока (2 буровых УНБТ-950L, 2 питающих Derrick Premium 250 / ГШН DE 250,
  1 вспомогательный ШН-150): `type`, `role`, привязка к площадке.
- **FR-02. Паспорт.** Цифровой паспорт: инвентарный номер, дата ввода, руководство,
  история ТО.
- **FR-03. Измерения.** Приём измерений через API и симулятор; 13 кодов параметров
  (см. §3.2), 24 регламента (13/6/5 по типам насосов).
- **FR-04. Регламенты.** Пороги `warn_min/warn_max/crit_min/crit_max` (min nullable),
  единица измерения и действие; `equipment_type` совпадает с `equipment.type`.
- **FR-05. Дедупликация задач.** Одна открытая задача на пару
  `(equipment_id, parameter)`.
- **FR-06. Эскалация.** `warn` → `planned`; `crit` → `urgent`; `warn → crit` —
  эскалация без создания дубля.
- **FR-07. Автозакрытие и гистерезис.** Закрытие после K подряд `ok`.
- **FR-08. Светофор.** Статусы `ok/warn/crit/unknown`, худший статус оборудования.
- **FR-09. Журнал событий.** Последние события задач и критические измерения.
- **FR-10. Демо-режим.** Симулятор, кнопки «Смоделировать аварию» и «Сбросить демо»,
  cooldown 10 секунд.
- **FR-11. Дашборд.** Таблица светофора, активные задачи, HTMX-автообновление.
- **FR-12. Доступ к API.** `X-API-Key` для изменяющих запросов.
- **FR-13. Retention.** Удаление измерений старше `RETENTION_HOURS`.
- **FR-14. Автосед и восстановление.** Заполнение пустой БД и закрытие осиротевших
  задач при рестарте.
- **FR-15. Process mining (этап 8).** Аналитика по журналу событий: MTTR, доля
  автозакрытий, эскалации, просроченные задачи, карта переходов; экспорт event log
  в CSV (XES/pm4py — фаза 2, ADR-016).

### 4.7. Требования к данным (ФТТ)

- ER-модель: `rig`, `equipment`, `passport`, `maintenance_history`,
  `regulation`, `measurement`, `maintenance_task`, `task_event` (см. раздел 3).
- Журнал событий задач `task_event`: `task_id` (FK), `ts`, `activity`, `actor`,
  `details`; activity-коды `created`, `assigned`, `in_progress`, `done`, `closed`,
  `cancelled`, `escalated_warn_to_crit`, `auto_closed`; индекс `(task_id, ts)`.
- НСИ: коды параметров латиницей, единицы измерения и пороги — в `regulation`.
- Справочник русских подписей — в UI (`app/web/labels.py`), коды в API не меняются.
- Индекс `(equipment_id, measured_at)` для выборок измерений.

### 4.8. Связь с существующим окружением (ФТТ)

- Учётная система ТОиР, электронные таблицы и бумажные формуляры — источники первичного наполнения.
- Смежные учётные системы и интеграционная шина — **фаза 2**.
- API — точка интеграции: приём измерений отделён от источника данных, поэтому
  подключение Edge и учётных систем не ломает доменную модель.

### 4.9. Требования к переносу (миграции) данных (ФТТ)

- MVP работает на синтетических данных (`data/synthetic/*.json`).
- Оцифровка 30% бумажных паспортов — **фаза 2**.
- Форматы обмена: CSV и JSON; схема импорта согласуется с моделью данных.

### 4.10. Требования к пользовательскому интерфейсу (ФТТ)

- HMI-палитра, светлая и тёмная темы (`data-theme`, переключатель, localStorage).
- HTMX-автообновление с учётом `document.visibilityState`.
- Chart.js фиксированной версии через CDN с SRI.
- Контраст текста не ниже 4.5:1; подсказки и `title` у бейджей статусов.

### 4.11. Требования к отчётам (ФТТ)

- Светофор оборудования на дашборде.
- Журнал событий с временем, оборудованием, событием и уровнем.
- Process mining (этап 8): `GET /api/process/summary` — MTTR (медиана закрытия),
  процент автозакрытий, эскалации, просроченные задачи, топ переходов; карточка
  «Процесс ТО» на дашборде; `GET /api/process/export.csv` — event log
  (`case_id, activity, timestamp, task_id, equipment_id, parameter`). XES/pm4py — фаза 2.

### 4.12. Требования к документации (ФТТ)

- README, CODE_TOUR, DECISIONS, PROGRESS, API.md, CHEATSHEET_THEORY, GLOSSARY.
- Документы по ИБ — **фаза 2**.

### 4.13. Требования к средствам обучения (ФТТ)

- Инструкция на одну страницу для полевого персонала.
- Демо-режим как тренажёр: управляемая авария, сброс, журнал событий.

### 4.14. Требования к моделированию БП (ФТТ)

- BPMN жизненного цикла, IDEF0, UML, ER, Sequence и State-диаграммы.
- Все схемы — в [docs/DIAGRAMS.md](DIAGRAMS.md).

### 6. Требования к организации работ (ФТТ, кратко)

| Этап | Содержание | Контроль и приёмка |
|---|---|---|
| 0 | Skeleton, конфигурация, готовность к Render | `/health`, `ruff`, `pytest` |
| 1 | Документация полного объёма | Согласование BRD/SPEC |
| 2 | Модели, БД, автосед | `scripts/init_db.py`, проверка схемы |
| 3 | API и тесты | Swagger, `pytest` |
| 4 | Мониторинг и задачи | Тесты T-MON1..4 |
| 5 | Дашборд и график | Проверка в браузере |
| 6 | Демо-режим и симулятор | Смена статусов на Render |
| 7 | Упаковка и портфолио | README «с нуля» |
| 8 | Process mining и аналитика (план) | Отчёты, экспорт CSV/XES |

Порядок контроля и приёмки:

- Испытания: `ruff check .`, `pytest -v`, сценарии
  [docs/TEST_SCENARIOS.md](TEST_SCENARIOS.md).
- Опытно-промышленная эксплуатация (ОПЭ) на пилотном насосном блоке.
- Передача на поддержку: README, CODE_TOUR, PROGRESS, живая ссылка на Render.
- Гарантия: сопровождение и устранение дефектов в согласованный период.
