# Data Governance — управление данными пилота «Цифровая буровая»

**Статус:** рабочая версия 0.1 (Этап 8.2b) · **Дата:** 2026-12-18
**Область:** центральный контур MVP и подготовка к фазе 2; данные синтетические,
без ФИО и персональных данных.

> Документ описывает правила, роли и процессы управления данными. Инструментальный
> каталог данных, MDM и автоматизированный lineage — фаза 2; в MVP действуют
> документы, роли (целевая организационная модель) и контроль качества из
> [DATA_QUALITY.md](DATA_QUALITY.md). Решение — ADR-024 в [DECISIONS.md](DECISIONS.md).

**Связанные документы:** [docs/SPEC.md](SPEC.md) §4.4, §4.7, §4.8;
[docs/DATA_QUALITY.md](DATA_QUALITY.md); [docs/DATA_DICTIONARY.md](DATA_DICTIONARY.md);
[docs/PROCESS_MINING_SPEC.md](PROCESS_MINING_SPEC.md);
[docs/PROJECT_PASSPORT.md](PROJECT_PASSPORT.md); [docs/DECISIONS.md](DECISIONS.md).

---

## 1. Цели и принципы

| Принцип | Что означает в проекте |
|---|---|
| Единый источник истины | Канонические определения и структура — в [SPEC](SPEC.md), [DATA_DICTIONARY](DATA_DICTIONARY.md) и [PROCESS_MINING_SPEC](PROCESS_MINING_SPEC.md); при расхождении кода и SPEC — остановка и согласование |
| Прозрачность и прослеживаемость | Для каждого домена определены владелец, steward, источник, путь данных (lineage) и потребители |
| Качество по умолчанию | Правила [DATA_QUALITY](DATA_QUALITY.md) применяются к данным и метаданным; дубли, orphan-записи и устаревшие данные контролируются |
| Безопасность и минимализм | Секреты только в `.env`; изменяющие запросы защищены `X-API-Key`; в MVP нет ФИО, ПДн и коммерческой тайны; данные синтетические |
| Ответственность | У каждого домена есть Data Owner (бизнес-ответственный) и Data Steward (сопровождение определений и качества); техническое хранение — Data Custodian |
| Управляемость изменений | Изменение структуры, справочников, порогов и контрактов данных — через ADR, тесты и обновление документации |
| Ограничение объёма | MVP фиксирует правила и роли документарно; автоматизация каталога, SSO/роли/аудит, MDM и интеграции — фаза 2 |

---

## 2. Роли

Без ФИО: роли приведены в терминах ИТ-портфеля (см. [PROJECT_PASSPORT](PROJECT_PASSPORT.md) §3,
[INITIATIVE_CARD](INITIATIVE_CARD.md) §1.1). В MVP таблица `users` отсутствует
(ADR-004), поэтому разделение прав по ролям не реализовано; RACI и роли даны как
целевая организационная модель пилота и фазы 2 (SSO, роли, аудит).

| Роль | Определение | Кто в проекте (роль, не ФИО) | Ответственность |
|---|---|---|---|
| **Data Owner** | Владелец домена данных, отвечающий за смысл, качество и использование данных | Функциональный заказчик / владелец БП «ТОиР бурового оборудования»; для отдельных доменов — делегированные главный механик и инженер по надёжности | Утверждает определения, правила качества, доступ, изменения и инциденты; принимает результат |
| **Data Steward** | Сопровождающий домена: ведёт определения, правила DQ, словарь, контракты, разбирает инциденты | Бизнес-аналитик (координация), инженер по надёжности (измерения/регламенты), инженер ПТО (паспорта), ответственный за задачи ТО (главный механик/назначенный инженер) | Поддерживает актуальность [DATA_DICTIONARY](DATA_DICTIONARY.md), [DATA_QUALITY](DATA_QUALITY.md), data contract и lineage; готовит изменения для утверждения Data Owner |
| **Data Custodian** | Технический хранитель: БД, бэкапы, доступ, конфигурация хранения | Администратор системы / ИТ-менеджер (БИМ) и команда сопровождения | Обеспечивает хранение, retention, доступ, секреты, резервное копирование (в MVP — автосед и эфемерная ФС), технические проверки DQ |
| **Потребители данных** | Пользователи данных и отчётов | Инженер по надёжности, главный механик, инженер ПТО, бурильщик, слесарь КИПиА, бизнес-аналитик, внешние интеграции (фаза 2) | Используют данные по назначению; сообщают об инцидентах качества и изменениях требований |
| **Система (технический актор)** | Автоматический контур MVP | `monitoring`, `simulator`, `process_analytics`, `retention`, `seed`, API | Создаёт задачи и события, классифицирует статусы, пишет event log, применяет retention; действует по утверждённым правилам |

---

## 3. Домены данных

| Домен | Таблицы / артефакты | Data Owner (роль) | Data Steward (роль) | Data Custodian | Основные потребители | Ключевые правила |
|---|---|---|---|---|---|---|
| **Оборудование и паспорта** | `rig`, `equipment`, `passport`, `maintenance_history`; PDF-руководства `app/static/manuals/` | Главный механик / функциональный заказчик | Инженер ПТО | Администратор / ИТ-менеджер (БИМ) | Инженер по надёжности, главный механик, инженер ПТО, бурильщик | Уникальность `passport.equipment_id`; уникальность `serial_no` (DQ); `rig_id` существует; дата ввода и инвентарный номер обязательны |
| **Измерения и телеметрия** | `measurement`; сценарий `data/synthetic/measurements_*.json` | Главный механик / функциональный заказчик | Инженер по надёжности | Администратор / ИТ-менеджер (БИМ) | `monitoring`, дашборд, карточка оборудования, retention, аналитика | 13 кодов параметров; 5 единиц / 43 ряда; UTC; запрет будущего `measured_at`; свежесть `STALE_SECONDS`/`DEMO_STALE_SECONDS`; retention 72/720 ч; санити-диапазоны DQ |
| **Регламенты и пороги** | `regulation`; `data/synthetic/regulations.json` | Главный механик | Инженер по надёжности | Администратор / ИТ-менеджер (БИМ) | `monitoring`, инженер по надёжности, администратор | 24 регламента (13 `mud_pump` / 6 `charge_pump` / 5 `aux_pump`); 4 порога (`min` nullable), `warn`/`crit` согласованы; единица измерения; действие и `interval_hours`; изменение — через ADR/тесты/DQ |
| **Задачи ТО и event log** | `maintenance_task`, `task_event` (логически `task_events`); CSV-экспорт | Главный механик / функциональный заказчик | Инженер по надёжности / ответственный за процесс ТО | Администратор / ИТ-менеджер (БИМ) | Слесарь КИПиА, инженер по надёжности, главный механик, `process_analytics` | Одна открытая задача на пару; допустимые переходы; `closed_at`/`closed_reason`; append-only event log; allowed `activity`; `case_id = task_id` |
| **НСИ и справочники** | Коды параметров, статусов, приоритетов, `closed_reason`, `activity`; русские подписи `app/web/labels.py`; единицы в `regulation.unit` | Функциональный заказчик / главный механик | Бизнес-аналитик | Администратор / ИТ-менеджер (БИМ) | Все сервисы, API, UI, интеграции | Коды латиницей и неизменны в API; русские подписи только в UI; изменение кода — ломающее изменение контракта |

---

## 4. Процессы управления данными

### 4.1. Изменение структуры данных (схемы)

1. Инициатор (BA/Steward/команда) описывает изменение и причину.
2. Data Owner домена подтверждает необходимость и влияние на потребителей.
3. Принимается ADR в [DECISIONS.md](DECISIONS.md); при изменении публичных
   контрактов обновляется [API.md](API.md) и [SPEC.md](SPEC.md) (источник истины).
4. Обновляются модели/схемы/тесты (в рамках этапа разработки), затем
   [DATA_DICTIONARY.md](DATA_DICTIONARY.md), [DATA_QUALITY.md](DATA_QUALITY.md),
   [DIAGRAMS.md](DIAGRAMS.md), [PROCESS_MINING_SPEC.md](PROCESS_MINING_SPEC.md) — по
   принадлежности.
5. Для MVP: `python scripts/init_db.py --reset` пересоздаёт схему и автосев
   (ADR-017). Alembic/миграции без пересоздания БД — фаза 2.
6. Проверки: `ruff check .`, `pytest -q`, SQL-контроли DQ, smoke-тест API/UI.

### 4.2. Изменение справочников и регламентов

- Коды параметров (`ParameterCode`), статусов (`TaskStatusCode`), приоритетов
  (`PriorityCode`) объявлены в `app/schemas/common.py`; константы статусов,
  приоритетов, причин закрытия и активностей — в `app/models/task.py` и
  `app/models/event.py`. Изменение набора кодов — изменение контракта API и
  event log, требует ADR, обновления [DATA_DICTIONARY](DATA_DICTIONARY.md),
  [PROCESS_MINING_SPEC](PROCESS_MINING_SPEC.md), тестов и UI-подписей.
- Пороги, единицы, действия и `interval_hours` регламентов ведутся в `regulation`
  (источник MVP — `data/synthetic/regulations.json`). Изменение порогов влияет на
  классификацию статусов, автосоздание/эскалацию/автозакрытие задач; требуется
  проверка тестами мониторинга и фиксация в истории изменений.
- Русские подписи (`app/web/labels.py`) не являются кодами данных и не попадают в
  БД/API/CSV; их изменение не требует миграции.
- В фазе 2 — реестр НСИ/справочники с ролями и версионированием; в MVP —
  документы, константы, тесты и ADR.

### 4.3. Инциденты качества данных

| Шаг | Действие | Ответственный |
|---|---|---|
| Обнаружение | SQL-контроли [DATA_QUALITY](DATA_QUALITY.md), падающий pytest, лог/warning, сообщение потребителя или замечание на UAT | Любой участник / система |
| Регистрация | Описание: домен, сущность, правило DQ, пример записей, влияние, дата | Data Steward |
| Триаж | Классификация: критичный (искажает статус/задачи/отчётность) / существенный / незначительный; поиск причины (код, данные, регламент, канал) | Data Steward + Data Owner |
| Устранение | Исправление данных или правила; для синтетики — `init_db --reset`/сброс демо; для кода — отдельный этап с тестом | Команда сопровождения / Custodian |
| Проверка | Повторный SQL/pytest, сверка метрик DQ, фиксация результата в [PROGRESS](internal/PROGRESS.md) | Data Steward |
| Профилактика | Новое DQ-правило/тест, обновление словаря/контракта, при необходимости ADR | Data Owner / Data Steward |

Примеры штатных контролируемых ситуаций: устаревшие измерения → статус `unknown`
(не дефект); закрытие осиротевших задач при рестарте с `closed_reason = stale_restart`
(ADR-013); отсутствие регламента для типа оборудования → `unknown` + warning в лог.

### 4.4. Доступ и секреты

| Объект | Правило в MVP | Ссылка |
|---|---|---|
| Секреты (`API_KEY` и др.) | Только в `.env`/переменных окружения; `.env` в `.gitignore`; не логировать; в репозитории только `.env.example` без реальных значений | [SPEC](SPEC.md) §7, AGENTS.md |
| `X-API-Key` | Обязателен для `POST`/`PATCH` API и demo-эндпоинтов; сравнение через `secrets.compare_digest`; без/неверный ключ → `401` | ADR-004, `app/api/deps.py` |
| Ключ по умолчанию | При значении по умолчанию при старте пишется предупреждение; на пилоте/хостинге задаётся свой ключ | `app/main.py`, `render.yaml` |
| Чтение (GET) | Открыто by design для демонстрации и Swagger; rate limiting — фаза 2 | ADR-018 |
| UI-демо | Кнопки «Авария»/«Сброс» без ключа доступны только при `DEMO_MODE=true`, cooldown 10 с | `app/services/demo.py` |
| Роли и аудит | SSO, роли, аудит действий — фаза 2; в MVP `users` отсутствует | ADR-004, SPEC §4.4 |
| База данных | `data/*.db*` в `.gitignore`; локальная SQLite; на хостинге с эфемерной ФС пересоздаётся автосевом; в БД только синтетика | ADR-002, ADR-017 |
| Документы | Обезличены: без ФИО, ПДн, коммерческой тайны и названий конкретных компаний/вендоров | [PROJECT_PASSPORT](PROJECT_PASSPORT.md) |

### 4.5. Жизненный цикл данных и retention

| Этап | Правило | Ссылка |
|---|---|---|
| Поступление | API `POST /api/measurements` (Pydantic-валидация, UTC, запрет будущего времени), симулятор `DEMO_MODE`, автосев `data/synthetic/*.json` | SPEC §3, [API](API.md) |
| Хранение | SQLite `data/demo.db`; WAL + `busy_timeout=5000`; индексы `(equipment_id, measured_at)`, `(equipment_id, parameter, status)`, `(task_id, ts)`; FK с `ON DELETE CASCADE` | ADR-020, ADR-021 |
| Retention | Измерения старше `RETENTION_HOURS=72` (прод) или `DEMO_RETENTION_HOURS=720` (демо, 30 дней) удаляются фоновой задачей и при старте; задачи и event log не удаляются | ADR-021, `services/retention.py` |
| Рестарт/эфемерная ФС | При старте `create_all`, автосев, закрытие устаревших задач (`stale_restart`), retention; история и задачи не переживают рестарт хостинга | ADR-002, ADR-013, ADR-017 |
| Экспорт | CSV event log `GET /api/process/export.csv`; JSON API; XES — фаза 2 | ADR-016, ADR-022 |
| Архив/бэкапы | В MVP нет регламентного резервного копирования; для пилота/промышленной эксплуатации — фаза 2 | ADR-002, [PROJECT_PASSPORT](PROJECT_PASSPORT.md) §8 |
| Сброс демо | `POST /api/demo/reset` и UI-кнопка очищают измерения, задачи, историю и события с последующим пересевом; только `DEMO_MODE=true` | `services/demo.py`, SPEC §6 |

---

## 5. Data Lineage

Путь данных от источников до потребителей в MVP:

```mermaid
flowchart LR
    SYN["data/synthetic/*.json<br/>rig, equipment, паспорта, история, регламенты"] --> SEED["services/seed.py<br/>seed_if_empty · seed_history_if_empty"]
    HIS["measurements_history.json<br/>30 дней, 30 960 точек (5 единиц / 43 ряда)"] --> SEED
    SCEN["measurements_scenario.json<br/>6 шагов × 5 единиц × 43 значения"] --> SEED
    SEED --> DB[("SQLite data/demo.db")]
    SIM["services/simulator.py<br/>DEMO_MODE, шаг 8 с"] -->|"измерения"| MON["services/monitoring.py<br/>пороги, дедупликация, эскалация, автозакрытие"]
    APIIN["POST /api/measurements<br/>X-API-Key + Pydantic"] -->|"измерение UTC"| MON
    MON -->|"measurement, maintenance_task, task_event"| DB
    TASKS["POST/PATCH /api/tasks<br/>X-API-Key + Pydantic"] -->|"задачи и события"| DB
    DB --> RET["services/retention.py<br/>удаление measurement > 72/720 ч"]
    DB --> PA["services/process_analytics.py<br/>MTTR, автозакрытия, эскалации, переходы"]
    DB --> WEB["Web UI: /dashboard, /dashboard/table,<br/>/dashboard/tasks, /dashboard/events, /dashboard/process, /equipment/{id}"]
    DB --> APIOUT["REST API: /api/equipment, /api/measurements,<br/>/api/tasks, /api/dashboard/status, /api/process/*"]
    PA --> CSV["CSV: /api/process/export.csv"]
    PA --> PROC["Карточка «Процесс ТО» и отчёты"]
    PH2["Фаза 2: Edge-агрегаты → VSAT → приёмная зона;<br/>учётная система ТОиР и смежные системы"] -.->|"интеграция"| APIIN
```

| Поток | Источник | Преобразование / правило | Назначение | Потребители |
|---|---|---|---|---|
| Справочники и паспорта | `data/synthetic/*.json` | `seed_if_empty`, `seed_history_if_empty`; идемпотентность | `rig`, `equipment`, `passport`, `maintenance_history`, `regulation` | Дашборд, карточка, `monitoring` |
| История измерений | `measurements_history.json` (30 960 точек; 5 единиц / 43 ряда × 720) | `seed_measurements_history_if_empty` при количестве `< 500` строк | `measurement` | Карточка оборудования, дашборд |
| Сценарий/телеметрия | `measurements_scenario.json`, симулятор, API | Валидация Pydantic, UTC, `check_regulations`; статус и задачи | `measurement` → `maintenance_task` → `task_event` | Дашборд, API, process mining |
| Задачи | API `POST/PATCH /api/tasks`, `monitoring` | Машина переходов, `closed_at`/`closed_reason`, событие в той же транзакции | `maintenance_task`, `task_event` | UI, `process_analytics`, CSV |
| Аналитика процесса | `task_event`, `maintenance_task` | `process_analytics`: медианы, доли, переходы | `/api/process/summary`, `/dashboard/process` | Инженер по надёжности, главный механик, BA |
| Экспорт | `task_event` JOIN `maintenance_task` | Упорядочивание по `ts, id`; колонки `case_id, activity, timestamp, task_id, equipment_id, parameter` | CSV-файл | Аналитики, внешние инструменты, фаза 2 (XES) |
| Очистка | `measurement` | Retention по эффективному сроку, батчи по 1000 | Удаление старых измерений | — |
| Фаза 2 | Edge-агрегаты, VSAT, учётная система ТОиР | Интеграция через API/шину, XES/ETL | Расширение контура | Пилот/промышленная эксплуатация |

---

## 6. Data Steward: зоны ответственности по доменам

| Домен | Фокус Data Steward | Артефакты и ритм |
|---|---|---|
| Оборудование и паспорта | Полнота паспортов, инвентарных номеров, истории ТО, ссылок на руководства; контроль дублей `serial_no` и `equipment_id` паспорта | [DATA_DICTIONARY](DATA_DICTIONARY.md) (разделы `rig`, `equipment`, `passport`, `maintenance_history`); сверка при оцифровке и UAT |
| Измерения и телеметрия | 13 кодов параметров и их распределение по типам насосов, единицы, UTC, свежесть, диапазоны, retention, отсутствие будущих меток | [DATA_QUALITY](DATA_QUALITY.md) §3, §5; SQL-контроли; анализ статусов `unknown` |
| Регламенты и пороги | 24 регламента (13/6/5) и совпадение `equipment_type` с `equipment.type`; согласованность 4 порогов, `min` nullable, действие, `interval_hours`; отсутствие регламента → `unknown` | [DATA_QUALITY](DATA_QUALITY.md) §3.2; `services/seed.py` (валидация типов); тесты `monitoring`; ревью изменений регламентов |
| Задачи ТО и event log | Одна открытая задача на пару, допустимые переходы, `closed_at`/`closed_reason`, полнота и порядок событий | [PROCESS_MINING_SPEC](PROCESS_MINING_SPEC.md) §4–§7; [DATA_QUALITY](DATA_QUALITY.md) §4, §7; метрики process mining |
| НСИ и справочники | Коды латиницей, русские подписи только в UI, версионирование изменений | `app/schemas/common.py`, `app/models/*.py`, `app/web/labels.py`; [DATA_DICTIONARY](DATA_DICTIONARY.md) справочники |
| Data contract | Актуальность контрактов `measurement` и `task_events`, уведомление потребителей об изменениях | Раздел 7 настоящего документа |

Data Steward не подменяет Data Owner: он готовит предложения и контроль, а
утверждение изменений и приоритетов остаётся за Data Owner.

---

## 7. Data Contract

### 7.1. Шаблон контракта

| Раздел | Содержание |
|---|---|
| Идентификация | Имя набора данных, версия, статус, дата, домен |
| Владелец и роли | Data Owner, Data Steward, Data Custodian, потребители |
| Назначение | Зачем данные существуют и какие решения поддерживают |
| Источник и канал | Система-источник, способ поступления (API/симулятор/автосев/фаза 2) |
| Структура | Поля, типы, обязательность, ключи, связи (ссылка на [DATA_DICTIONARY](DATA_DICTIONARY.md)) |
| Правила качества | Валидность, полнота, уникальность, свежесть, согласованность (ссылка на [DATA_QUALITY](DATA_QUALITY.md)) |
| Частота и SLA | Ожидаемая частота поступления, допустимое устаревание, retention |
| Доступ и безопасность | Кто читает/пишет, защита ключом, отсутствие секретов/ПДн |
| Изменения | Порядок изменения: ADR, обновление документации/тестов, уведомление потребителей, версия |
| Ограничения | Что не входит в контракт и что отложено в фазу 2 |

### 7.2. Пример: `measurement` (измерения телеметрии)

| Раздел | Значение |
|---|---|
| Версия / статус | `v0.2` (MVP, Этап 8.3); данные синтетические |
| Домен | Измерения и телеметрия |
| Data Owner | Главный механик / функциональный заказчик (роль) |
| Data Steward | Инженер по надёжности (роль) |
| Data Custodian | Администратор / ИТ-менеджер (БИМ) (роль) |
| Потребители | `services/monitoring.py`, дашборд, карточка оборудования, retention, process mining (косвенно — через задачи) |
| Назначение | Фактические значения параметров насосного блока для классификации состояния, трендов и запуска регламентов |
| Источник и канал | `POST /api/measurements` (с `X-API-Key`), симулятор `DEMO_MODE`, автосев `measurements_scenario.json` / `measurements_history.json`; фаза 2 — Edge/VSAT и учётные системы |
| Структура | `id` (PK), `equipment_id` (FK → `equipment.id`, `CASCADE`, not null), `parameter` (13 кодов `ParameterCode`: `pressure_discharge`, `pressure_inlet`, `temperature_mud`, `temperature_bearing`, `temperature_reducer`, `vibration`, `stroke_rate`, `compensator_pressure`, `lube_pressure`, `level_doliv`, `current_motor`, `power_kw`, `motor_hours`; not null), `value` (`float`, not null), `measured_at` (UTC datetime, not null, по умолчанию `utcnow()`) |
| Ключи | Суррогатный `id`; логический ключ выборки — `(equipment_id, parameter, measured_at)`; `UNIQUE` не задан, дубли измерений контролируются DQ |
| Правила качества | Код параметра из справочника (13 кодов; распределение по `equipment.type`: 13/6/5); `equipment_id` существует; `measured_at` не в будущем (API); числовое значение; UTC; свежесть 60 с (300 с в `DEMO_MODE`); симптом `unknown` при устаревании; санити-диапазоны (МПа/°C/мм/с/ход/мин/%/А/кВт/ч) и монотонность `motor_hours` по каждой единице — DQ; последний шаг сценария `recovery` и последние точки истории — в норме |
| Частота и SLA | Поступление по событию; в демо — шаг симулятора 8 с по всем 5 единицам и 43 парам «единица × параметр» (`motor_hours` — раз в 5 шагов, монотонно по каждой единице); допустимое устаревание 60/300 с; retention 72 ч (прод) / 720 ч (демо) |
| Доступ | `POST /api/measurements` — только с `X-API-Key`; чтение `GET /api/equipment/{id}/measurements` и UI — открыто by design (ADR-018) |
| Изменения | Новый параметр/поле/порог — ADR + обновление [API.md](API.md), [DATA_DICTIONARY.md](DATA_DICTIONARY.md), [DATA_QUALITY.md](DATA_QUALITY.md), [PROCESS_MINING_SPEC.md](PROCESS_MINING_SPEC.md) (при влиянии на event log) и тестов |
| Ограничения | Нет потоковой передачи сырых данных и offline-синхронизации (фаза 2); нет гарантии доставки и SLA канала в MVP; синтетика |

### 7.3. Пример: `task_events` (журнал событий задач)

| Раздел | Значение |
|---|---|
| Версия / статус | `v0.1` (MVP, Этап 8.2b); физическая таблица — `task_event`, логическая модель — `task_events` |
| Домен | Задачи ТО и event log |
| Data Owner | Главный механик / функциональный заказчик (роль) |
| Data Steward | Инженер по надёжности / ответственный за процесс ТО (роль) |
| Data Custodian | Администратор / ИТ-менеджер (БИМ) (роль) |
| Потребители | `services/process_analytics.py`, `GET /api/process/summary`, `GET /api/process/export.csv`, карточка «Процесс ТО», дашборд, BI/аналитики (фаза 2) |
| Назначение | Прослеживаемость жизненного цикла задачи ТО и расчёт метрик процесса (MTTR, доля автозакрытий, эскалации, просроченные, карта переходов) |
| Источник и канал | `services/monitoring.py` (автосоздание, эскалация, автозакрытие, закрытие при рестарте) и `POST/PATCH /api/tasks`; запись в той же транзакции, что и изменение задачи |
| Структура | Физически: `id` (PK), `task_id` (FK → `maintenance_task.id`, `CASCADE`, not null), `ts` (UTC, not null), `activity` (`varchar(40)`, not null), `actor` (`varchar(50)`, not null, default `system`), `details` (text, nullable). Логически и в экспорте: `case_id = task_id`, `timestamp = ts`, `equipment_id` и `parameter` — JOIN с `maintenance_task` |
| Ключи | Суррогатный `id`; логическая связка `case_id = task_id`; порядок событий кейса — `(ts, id)` |
| Правила качества | Допустимые `activity`: `created`, `assigned`, `in_progress`, `done`, `closed`, `cancelled`, `escalated_warn_to_crit`, `auto_closed`; `actor`: `system`/`api`; первое событие кейса — `created`; `ts` не раньше `task.created_at`; события не переписываются (append-only); `closed`/`auto_closed` и `cancelled` отражают завершение; orphan-события запрещены; backfill — только идемпотентный SQL ([PROCESS_MINING_SPEC](PROCESS_MINING_SPEC.md) §6.4) |
| Частота и SLA | По событию изменения задачи (в реальном времени в рамках транзакции); пересборка по расписанию в MVP отсутствует; экспорт — по запросу |
| Доступ | Запись — только сервисы/API с `X-API-Key`; чтение — GET `/api/process/summary`, CSV-экспорт, UI (открыто by design) |
| Изменения | Новый код `activity`, поля или формат CSV — ADR + обновление [PROCESS_MINING_SPEC.md](PROCESS_MINING_SPEC.md), [API.md](API.md), [DATA_DICTIONARY.md](DATA_DICTIONARY.md), [DATA_QUALITY.md](DATA_QUALITY.md) и тестов; ломающие изменения согласуются с потребителями |
| Ограничения | Нет XES/pm4py, conformance checking, variants/bottleneck-отчётов и пересборки по расписанию (фаза 2); `crit_measurement` — внешний триггер, отдельной строкой не пишется |

---

## 8. Ссылки

- [docs/DECISIONS.md](DECISIONS.md) — ADR-002, ADR-004, ADR-012, ADR-013, ADR-016, ADR-017, ADR-018, ADR-020, ADR-021, ADR-022, ADR-024, ADR-025, ADR-026.
- [docs/SPEC.md](SPEC.md) — §4.4 (безопасность), §4.7 (данные), §6 (режимы).
- [docs/DATA_QUALITY.md](DATA_QUALITY.md) — правила качества, SQL и pytest-контроли.
- [docs/DATA_DICTIONARY.md](DATA_DICTIONARY.md) — поля, типы, справочники, примеры.
- [docs/PROCESS_MINING_SPEC.md](PROCESS_MINING_SPEC.md) — event log, DDL, метрики.
- [docs/DIAGRAMS.md](DIAGRAMS.md) — ER, sequence, BPMN и потоки данных.
- [docs/PROJECT_PASSPORT.md](PROJECT_PASSPORT.md) — роли, KPI, границы пилота.
- [docs/TEST_SCENARIOS.md](TEST_SCENARIOS.md) — проверки качества и приёмка.