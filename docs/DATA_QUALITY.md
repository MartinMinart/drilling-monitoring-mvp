# Data Quality — правила качества данных «Цифровая буровая»

**Статус:** рабочая версия 0.1 (Этап 8.2b) · **Дата:** 2026-12-18
**Область:** данные MVP: `rig`, `equipment`, `passport`, `maintenance_history`,
`regulation`, `measurement`, `maintenance_task`, `task_event` (логически
`task_events`). Данные синтетические.

> Документ описывает контрольные правила качества данных. Код, API и тесты в рамках
> этапа 8.2b не изменяются; правила проверяются SQL-запросами, тестами и приёмочными
> сценариями. Ссылки: [SPEC](SPEC.md) §3, §4.7, [DATA_DICTIONARY](DATA_DICTIONARY.md),
> [DATA_GOVERNANCE](DATA_GOVERNANCE.md), [PROCESS_MINING_SPEC](PROCESS_MINING_SPEC.md),
> [TEST_SCENARIOS](TEST_SCENARIOS.md).

---

## 1. Измерения качества

| Измерение | Определение | Пример нарушения в MVP |
|---|---|---|
| Полнота (completeness) | Все обязательные поля заполнены непустыми значениями | Пустой `equipment.serial_no`, отсутствие `task_event.created` у задачи |
| Валидность (validity) | Значения соответствуют типу, справочнику кодов и допустимому диапазону | `parameter = 'oil_level'`, `status = 'open'`, `activity = 'done'` с неверным кодом |
| Уникальность (uniqueness) | Нет запрещённых дублей; бизнес-ключи уникальны | Два паспорта на один насос (запрещено схемой), две открытые задачи на пару |
| Согласованность (consistency) | Связанные поля не противоречат друг другу | Задача `closed` без `closed_at` или `closed_reason`; событие после удаления задачи |
| Своевременность (timeliness) | Данные актуальны относительно `measured_at` и порога устаревания | Последнее измерение старше `STALE_SECONDS`; статус параметра `unknown` |
| Ссылочная целостность (integrity) | Нет «осиротевших» записей, FK указывают на существующие строки | `task_event.task_id` не найден в `maintenance_task` |
| Точность (accuracy) | Фактическое значение соответствует реальности | В MVP проверяется косвенно: синтетика и диапазоны; реальные замеры — пилот |

---

## 2. Обязательные поля по сущностям

`NOT NULL` в SQLAlchemy-моделях — жёсткое требование БД. Дополнительно контролируется,
что строковые значения не пустые (`TRIM(...) <> ''`).

| Сущность (таблица) | Обязательные поля (`NOT NULL`) | Необязательные (`nullable`) | Примечания |
|---|---|---|---|
| `rig` | `id`, `name` | — | Название буровой установки, например «БУ Северная-7» |
| `equipment` | `id`, `model`, `serial_no`, `install_date`, `type`, `rig_id`, `site` | — | `serial_no` — бизнес-ключ оборудования; `UNIQUE` в БД не задан, контролируется правилом DQ |
| `passport` | `id`, `equipment_id`, `inventory_no` | `pdf_manual_url` | `equipment_id` уникален (`UNIQUE`), связь 1:1 с оборудованием |
| `maintenance_history` | `id`, `equipment_id`, `date`, `type` | `comment` | Запись истории ТО в цифровом паспорте; в синтетике `days_ago`, дата = UTC-сегодня минус `days_ago` |
| `regulation` | `id`, `equipment_type`, `parameter`, `unit`, `warn_max`, `crit_max`, `action`, `interval_hours` | `warn_min`, `crit_min` | Минимумы nullable (для `motor_hours` только верхние границы); `interval_hours` по умолчанию 0 |
| `measurement` | `id`, `equipment_id`, `parameter`, `value`, `measured_at` | — | `measured_at` — UTC; по умолчанию `utcnow()` |
| `maintenance_task` | `id`, `equipment_id`, `parameter`, `type`, `priority`, `status`, `created_at` | `comment`, `closed_reason`, `closed_at` | `priority`/`status` — коды; `type` в автосозданной задаче равен `regulation.action` |
| `task_event` | `id`, `task_id`, `ts`, `activity`, `actor` | `details` | Логические `case_id = task_id`, `equipment_id` и `parameter` берутся JOIN с `maintenance_task` |

---

## 3. Допустимые значения, коды и диапазоны

### 3.1. Коды параметров и единицы

| Код параметра (`parameter`) | Русская подпись UI | Единица (`unit` в `regulation`) | Тип значения |
|---|---|---|---|
| `pressure_discharge` | Давление нагнетания | МПа | `float` |
| `pressure_inlet` | Давление на входе | МПа | `float` |
| `temperature_mud` | Температура раствора | °C | `float` |
| `temperature_bearing` | Температура подшипников | °C | `float` |
| `temperature_reducer` | Температура редуктора | °C | `float` |
| `vibration` | Вибрация | мм/с | `float` |
| `stroke_rate` | Частота ходов | ход/мин | `float` |
| `compensator_pressure` | Пневмокомпенсатор | МПа | `float` |
| `lube_pressure` | Давление смазки | МПа | `float` |
| `level_doliv` | Уровень долива | % | `float` |
| `current_motor` | Ток привода | А | `float` |
| `power_kw` | Мощность | кВт | `float` |
| `motor_hours` | Моточасы | ч | `float` (в синтетике — монотонный рост) |

В API `parameter` ограничен `ParameterCode` (13 кодов, `app/schemas/common.py`);
иное значение → `422`. В БД `CHECK` на код параметра не создаётся, поэтому
DQ-проверка по `measurement.parameter`, `regulation.parameter` и
`maintenance_task.parameter` обязательна. Русские подписи — только в UI
(`app/web/labels.py`), в БД и API — латинские коды. Распределение по типам
оборудования: `mud_pump` — все 13, `charge_pump` — 6 (`pressure_discharge`,
`temperature_bearing`, `vibration`, `motor_hours`, `current_motor`, `power_kw`),
`aux_pump` — 5 (`pressure_discharge`, `temperature_bearing`, `vibration`,
`motor_hours`, `current_motor`).

### 3.2. Пороги регламента и классификация

Синтетические регламенты: 24 записи — 13 для `mud_pump`, 6 для `charge_pump`,
5 для `aux_pump` (`data/synthetic/regulations.json`; действия — поле `action`):

| `equipment_type` | Параметр | `warn_min` | `warn_max` | `crit_min` | `crit_max` | Единица | `interval_hours` |
|---|---|---|---|---|---|---|---|
| mud_pump | pressure_discharge | 20.0 | 26.5 | 16.0 | 28.0 | МПа | 0 |
| mud_pump | pressure_inlet | 0.3 | 1.0 | 0.2 | 1.5 | МПа | 0 |
| mud_pump | temperature_mud | `null` | 50.0 | `null` | 60.0 | °C | 0 |
| mud_pump | temperature_bearing | `null` | 70.0 | `null` | 80.0 | °C | 0 |
| mud_pump | temperature_reducer | `null` | 70.0 | `null` | 80.0 | °C | 0 |
| mud_pump | vibration | `null` | 7.0 | `null` | 11.0 | мм/с | 0 |
| mud_pump | stroke_rate | `null` | 115.0 | `null` | 125.0 | ход/мин | 0 |
| mud_pump | compensator_pressure | 2.0 | 4.5 | 1.0 | 5.5 | МПа | 0 |
| mud_pump | lube_pressure | 0.15 | 0.5 | 0.08 | 0.7 | МПа | 0 |
| mud_pump | level_doliv | 40.0 | 95.0 | 20.0 | 100.0 | % | 0 |
| mud_pump | current_motor | `null` | 115.0 | `null` | 130.0 | А | 0 |
| mud_pump | power_kw | `null` | 950.0 | `null` | 1050.0 | кВт | 0 |
| mud_pump | motor_hours | `null` | 5000.0 | `null` | 6000.0 | ч | 500 |
| charge_pump | pressure_discharge | 0.3 | 0.9 | 0.2 | 1.2 | МПа | 0 |
| charge_pump | temperature_bearing | `null` | 65.0 | `null` | 75.0 | °C | 0 |
| charge_pump | vibration | `null` | 4.5 | `null` | 7.1 | мм/с | 0 |
| charge_pump | motor_hours | `null` | 4000.0 | `null` | 5000.0 | ч | 500 |
| charge_pump | current_motor | `null` | 340.0 | `null` | 380.0 | А | 0 |
| charge_pump | power_kw | `null` | 200.0 | `null` | 220.0 | кВт | 0 |
| aux_pump | pressure_discharge | 0.2 | 1.0 | 0.1 | 1.5 | МПа | 0 |
| aux_pump | temperature_bearing | `null` | 70.0 | `null` | 80.0 | °C | 0 |
| aux_pump | vibration | `null` | 7.0 | `null` | 11.0 | мм/с | 0 |
| aux_pump | motor_hours | `null` | 4000.0 | `null` | 6000.0 | ч | 500 |
| aux_pump | current_motor | `null` | 45.0 | `null` | 55.0 | А | 0 |

Для max-only и счётчиковых параметров `warn_min`/`crit_min` — `null`; для min-only
параметров (`pressure_inlet`, `lube_pressure`, `level_doliv`) верхние границы
заданы (`warn_max`/`crit_max` — NOT NULL) как физические пределы, а нижние —
рабочие пороги. `regulation.equipment_type` обязан совпадать с типом оборудования
из `equipment.json` (валидация в `services/seed.py`).

Правила классификации (`services/monitoring.py`, [SPEC](SPEC.md) §3.3):

1. `crit`, если `crit_min` не `null` и `value < crit_min`, либо `crit_max` не `null`
   и `value > crit_max`.
2. Иначе `warn`, если `warn_min` не `null` и `value < warn_min`, либо `warn_max`
   не `null` и `value > warn_max`.
3. Иначе `ok`.

Сравнения строгие (`<`/`>`): значение, равное `warn_max` или `crit_max`, не является
нарушением соответствующего порога само по себе. Порядок порогов для валидного
регламента: `crit_min <= warn_min < warn_max <= crit_max` (для непустых минимумов).

Светофор оборудования: статус параметра — `ok / warn / crit / unknown`; итоговый
статус оборудования = худший по всем параметрам в порядке
`crit > warn > unknown > ok` (порядок сортировки дашборда `STATUS_RANK`). Если для
типа оборудования нет регламентов, статус — `unknown`.

### 3.3. Диапазоны и sanity-правила

В MVP API и схема БД **не блокируют** диапазон `measurement.value` (кроме типа
`float`); диапазонная валидность контролируется DQ-правилами и тестами. Для
синтетического набора ориентиры:

| Тип | Параметр | Синтетическая история (30 дней, почасово) | Сценарий демо | Рекомендуемое sanity-правило DQ |
|---|---|---|---|---|
| mud_pump | pressure_discharge | 22.22–25.78 | 23.5–29.5 | `value >= 0` |
| mud_pump | pressure_inlet | 0.41–0.49 | 0.5 | `value >= 0` |
| mud_pump | temperature_mud | 35.06–44.97 | 41–63 | конечное число |
| mud_pump | temperature_bearing | 49.12–62.99 | 55 | конечное число |
| mud_pump | temperature_reducer | 49.02–63.0 | 58–74 | конечное число |
| mud_pump | vibration | 4.91–6.29 | 3.2–12.0 | `value >= 0` |
| mud_pump | stroke_rate | 80.56–103.28 | 95–120 | `value >= 0` |
| mud_pump | compensator_pressure | 2.69–3.81 | 3.0–5.0 | `value >= 0` |
| mud_pump | lube_pressure | 0.21–0.24 | 0.12–0.25 | `value >= 0` |
| mud_pump | level_doliv | 55.07–64.99 | 35–70 | `0 <= value <= 100` |
| mud_pump | current_motor | 80.52–103.49 | 85–135 | `value >= 0` |
| mud_pump | power_kw | 666.36–854.63 | 780–1080 | `value >= 0` |
| mud_pump | motor_hours | 800–1919 (SN-001: 1200 → 1919) | 800–1225 | `value >= 0`, не убывает |
| charge_pump | pressure_discharge | 0.47–0.73 | 0.58–1.3 | `value >= 0` |
| charge_pump | temperature_bearing | 45.6–58.48 | 49–78 | конечное число |
| charge_pump | vibration | 3.15–4.05 | 2.4–8.0 | `value >= 0` |
| charge_pump | motor_hours | 600–1369 | 600–675 | `value >= 0`, не убывает |
| charge_pump | current_motor | 238.78–305.7 | 250–390 | `value >= 0` |
| charge_pump | power_kw | 140.13–179.87 | 150–225 | `value >= 0` |
| aux_pump | pressure_discharge | 0.42–0.78 | 0.6–1.7 | `value >= 0` |
| aux_pump | temperature_bearing | 49.16–62.84 | 55–83 | конечное число |
| aux_pump | vibration | 4.91–6.28 | 3.5–12.0 | `value >= 0` |
| aux_pump | motor_hours | 400–1119 | 400–425 | `value >= 0`, не убывает |
| aux_pump | current_motor | 31.62–40.48 | 30–58 | `value >= 0` |

Примечание: пики сценария превышают `crit_max` для демонстрации срабатывания
регламента, а последний шаг сценария (`recovery`) возвращает все 43 ряда в норму —
это штатное поведение синтетики, а не дефект качества. В
`measurements_history.json` (история измерений) — 30 дней × 24 ч × 43 ряда
(5 единиц × их параметры) = **30 960** точек (по 720 на ряд); последние точки
всех рядов в норме, `motor_hours` строго возрастает. В сценарии
`measurements_scenario.json` — 6 шагов × 43 значения = **258** значений
(формат `steps[].values[serial_no][parameter]`).

### 3.4. Что проверяется на входе API, а что — DQ-контролем

| Правило | Где проверяется | Поведение |
|---|---|---|
| `parameter` из справочника | Pydantic (`ParameterCode`) | `422` |
| `equipment_id` существует | Роутер `POST /api/measurements`, `POST /api/tasks` | `404` |
| `measured_at` не в будущем | Роутер `POST /api/measurements` | `422` |
| `value` — число | Pydantic `float` | `422` при нечисловом значении |
| Диапазон `value`, `CHECK` на коды статусов/активностей | В MVP не блокируется | DQ-правила, SQL, pytest |
| `X-API-Key` для изменяющих запросов | `require_api_key` | `401` |
| Недопустимый переход статуса задачи | `ALLOWED_TRANSITIONS` в `services/monitoring.py` | `409` |

---

## 4. Уникальность, дедупликация и идемпотентность

### 4.1. Ограничения БД

- `passport.equipment_id` — `UNIQUE` + FK на `equipment.id` (`ON DELETE CASCADE`):
  у одного насоса не более одного цифрового паспорта.
- `equipment.serial_no` — бизнес-ключ, но **не** `UNIQUE` в схеме MVP. Правило DQ:
  серийные номера в пределах контура уникальны; дубли выявляются SQL-проверкой.
- Дедупликация открытых задач — логическая, на уровне сервиса
  `monitoring.open_task`: одна открытая задача на `(equipment_id, parameter)`,
  где открытые статусы — `created`, `assigned`, `in_progress`, `done`. Частичного
  `UNIQUE`-индекса в SQLite MVP нет; корректность обеспечивается сервисом и тестами.
- `task_event` не имеет ограничения уникальности на `(task_id, activity, ts)`:
  журнал append-only, дубли предотвращаются бизнес-правилами и идемпотентной
  процедурой восстановления ([PROCESS_MINING_SPEC](PROCESS_MINING_SPEC.md) §6.4).

### 4.2. Идемпотентность автосева

| Функция | Условие-«страж» | Поведение при повторе |
|---|---|---|
| `seed_if_empty` | В БД есть хотя бы одна строка `equipment` | Ничего не делает |
| `seed_history_if_empty` | Есть хотя бы одна строка `maintenance_history` | Ничего не делает |
| `seed_measurements_if_empty` | Есть хотя бы одна строка `measurement` | Ничего не делает |
| `seed_measurements_history_if_empty` | Число строк `measurement` >= `HISTORY_MIN_ROWS = 500` | Ничего не делает; иначе добавляет историю (30 960 строк по 5 единицам / 43 рядам) |
| `init_db.py --reset` | Флаг `--reset` | `drop_all` → `create_all` → автосев; используется после правок моделей |

Порядок в `lifespan`: `seed_if_empty` → `seed_measurements_history_if_empty` →
`seed_measurements_if_empty` → `close_stale_tasks` → `purge_old_measurements`.

### 4.3. Дедупликация при мониторинге

- `warn` при отсутствии открытой задачи → создаётся задача `planned`.
- `crit` при отсутствии открытой задачи → создаётся задача `urgent`.
- `warn → crit` при открытой `planned` → эскалация `planned → urgent`, событие
  `escalated_warn_to_crit`, новая задача не создаётся.
- Повторный `crit` по той же паре при открытой задаче → дубль не создаётся.
- `ok`: автозакрытие после `AUTO_CLOSE_K` (по умолчанию 3) последних измерений
  подряд со статусом `ok`; задача переходит в `closed`, `closed_reason = auto_ok`.

---

## 5. Свежесть, устаревание и retention

| Параметр | Значение | Где используется |
|---|---|---|
| `STALE_SECONDS` | 60 с (прод/по умолчанию) | `Settings.stale_limit_seconds` вне `DEMO_MODE` |
| `DEMO_STALE_SECONDS` | 300 с при `DEMO_MODE=true` | ADR-013; эффективный порог свежести |
| `RETENTION_HOURS` | 72 ч (прод/по умолчанию) | `purge_old_measurements`, фоновая задача retention |
| `DEMO_RETENTION_HOURS` | 720 ч (30 дней) при `DEMO_MODE=true` | ADR-021; хранение истории для графика `month` |
| `retention_interval_seconds` | 600 с | Периодическая очистка |
| `open_overdue_minutes` | 60 мин | Метрика `open_overdue` (открытые задачи старше порога) |

Правила:

- Если по параметру нет измерения или последнее измерение старше эффективного порога
  свежести, статус параметра — `unknown`; оборудование получает `unknown`, если нет
  более «худшего» `crit`/`warn`.
- При старте (`close_stale_tasks`) открытые задачи, чьё последнее измерение устарело,
  переводятся в `cancelled`, `closed_at = now(UTC)`,
  `closed_reason = stale_restart`; задача без измерений не трогается. Событие —
  `cancelled` с `details = closed_reason=stale_restart`.
- Retention удаляет только `measurement` старше эффективного срока (батчами по 1000
  с коммитом на батч); задачи и event log не удаляются. После удаления старых
  измерений статус параметра может стать `unknown` — это ожидаемое поведение.

---

## 6. Ссылочная целостность, каскады и orphan-записи

| Дочерняя таблица | Поле | Родительская таблица | `ON DELETE` в схеме | ORM-каскад |
|---|---|---|---|---|
| `equipment` | `rig_id` | `rig.id` | `CASCADE` | `Rig.equipment` |
| `passport` | `equipment_id` | `equipment.id` | `CASCADE` | `Equipment.passport` (`all, delete-orphan`) |
| `maintenance_history` | `equipment_id` | `equipment.id` | `CASCADE` | `Equipment.history` (`all, delete-orphan`) |
| `measurement` | `equipment_id` | `equipment.id` | `CASCADE` | `Equipment.measurements` (`all, delete-orphan`) |
| `maintenance_task` | `equipment_id` | `equipment.id` | `CASCADE` | `Equipment.tasks` (`all, delete-orphan`) |
| `task_event` | `task_id` | `maintenance_task.id` | `CASCADE` | нет отдельного relationship с каскадом; удаление задачи в ORM/БД должно приводить к удалению событий |

**Важно про SQLite в MVP.** В `app/database.py` включаются
`PRAGMA journal_mode=WAL` и `PRAGMA busy_timeout=5000`; `PRAGMA foreign_keys=ON`
явно не выставляется. Поэтому при прямых SQL-вставках/удалениях в обход ORM
проверка FK и каскады SQLite могут не срабатывать. Для MVP ссылочная целостность
обеспечивается ORM-каскадами, сервисами и DQ-проверками; включение
`foreign_keys=ON` (или переход на PostgreSQL) — кандидат в фазу 2 и отдельное
архитектурное решение.

Правила DQ: orphan-записи не допускаются (0 строк); `rig_id` каждой единицы
оборудования существует; удаление оборудования не оставляет паспорт, историю,
измерения, задачи и события.

---

## 7. Правила event log (`task_event` / логически `task_events`)

| Правило | Требование | Проверка |
|---|---|---|
| Обязательные поля | `task_id`, `ts`, `activity`, `actor` не пусты; `details` опционален | `NOT NULL`, SQL completeness |
| Допустимые `activity` | `created`, `assigned`, `in_progress`, `done`, `closed`, `cancelled`, `escalated_warn_to_crit`, `auto_closed` | Константы `app/models/event.py`; SQL `IN (...)` |
| Упорядоченность | Время `ts` в UTC; выборка и анализ упорядочены по `(ts, id)` | `iso_utc` в CSV/API; SQL-проверка порядка |
| Причинность | Первое событие задачи по `(ts, id)` — `created`; `ts` события не раньше `created_at` задачи | SQL с `ROW_NUMBER()` |
| Связь с задачей | `task_id` ссылается на существующую `maintenance_task`; `case_id = task_id` | FK + orphan-check |
| Полнота жизненного цикла | Задача `closed` имеет событие `closed` или `auto_closed`; задача `cancelled` — событие `cancelled` | SQL `NOT EXISTS` |
| Источник (`actor`) | `system` (monitoring/автозакрытие/рестарт) или `api` (POST/PATCH задач) | Контроль значений |
| Детали (`details`) | Контекст: `priority=...`, `closed_reason=...`, `planned -> urgent`, `manual planned -> urgent` | Согласованность с полями задачи |
| Append-only | События не переписываются; запись в той же транзакции, что и изменение задачи | Код `services/event_log.py`; тесты `test_process.py` |
| Пересборка | В MVP по расписанию отсутствует; `init_db --reset`/сброс демо очищают журнал вместе с задачами; backfill — ручной идемпотентный SQL | [PROCESS_MINING_SPEC](PROCESS_MINING_SPEC.md) §6.4, §7 |

Соответствие активностей и статусов — в [PROCESS_MINING_SPEC](PROCESS_MINING_SPEC.md) §4
и §5.3; русские подписи — только в UI (`app/web/labels.py`), в БД/API/CSV — коды.

---

## 8. Метрики качества и контроль

| Метрика DQ | Формула / правило | Целевое значение в MVP | Как проверяется |
|---|---|---|---|
| Полнота обязательных полей | Доля строк без пустых обязательных полей | 100% | `NOT NULL` + SQL `TRIM` |
| Валидность кодов | Доля строк с допустимыми `parameter`, `status`, `priority`, `activity`, `closed_reason` | 100% | Pydantic (API), константы, SQL |
| Валидность диапазонов | Доля измерений, проходящих sanity-правила | 100% для штатной синтетики (пики допустимы) | SQL, тесты |
| Уникальность паспортов | Дублей `passport.equipment_id` нет | 0 дублей | `UNIQUE` + SQL |
| Уникальность `serial_no` | Дублей серийных номеров нет | 0 дублей | SQL |
| Уникальность открытых задач | Не более одной открытой задачи на `(equipment_id, parameter)` | 0 нарушений | Сервис + SQL + pytest |
| Своевременность | Доля параметров оборудования с последним измерением не старше эффективного порога | 100% для активного демо-контура (вне штатного `unknown`) | SQL + `GET /api/dashboard/status` |
| Согласованность задач | Закрытые/отменённые задачи имеют `closed_at` и `closed_reason`; открытые — не имеют; причина соответствует статусу | 0 нарушений | SQL + тесты |
| Ссылочная целостность | 0 orphan-записей по всем FK | 0 | SQL + ORM-тесты |
| Целостность event log | 0 недопустимых активностей, 0 orphan, первое событие `created`, завершение отражено | 0 нарушений | SQL + `test_process.py` |
| Идемпотентность сева | Повторный запуск не удваивает строки | 0 дублей | `test_seed.py` |

---

## 9. Примеры SQL-проверок (SQLite)

Запросы приведены как шаблоны контроля; пороги свежести и retention подставляются из
настроек. Время в БД — UTC.

```sql
-- 1. Полнота: пустые строки в обязательных текстовых полях
SELECT 'equipment' AS entity, COUNT(*) AS violations
FROM equipment
WHERE TRIM(COALESCE(model, '')) = ''
   OR TRIM(COALESCE(serial_no, '')) = ''
   OR TRIM(COALESCE(site, '')) = '';

SELECT 'maintenance_task' AS entity, COUNT(*) AS violations
FROM maintenance_task
WHERE TRIM(COALESCE(type, '')) = '';

-- 2. Валидность: коды параметров и статусов
SELECT COUNT(*) AS bad_parameters
FROM measurement
WHERE parameter NOT IN ('pressure_discharge', 'pressure_inlet', 'temperature_mud', 'temperature_bearing', 'temperature_reducer', 'vibration', 'stroke_rate', 'compensator_pressure', 'lube_pressure', 'level_doliv', 'current_motor', 'power_kw', 'motor_hours');

SELECT COUNT(*) AS bad_equipment_types
FROM equipment
WHERE type NOT IN ('mud_pump', 'charge_pump', 'aux_pump')
   OR (role IS NOT NULL AND role NOT IN ('main', 'charge', 'aux'));

SELECT COUNT(*) AS unknown_regulation_types
FROM regulation r
WHERE NOT EXISTS (SELECT 1 FROM equipment e WHERE e.type = r.equipment_type);

SELECT COUNT(*) AS bad_activities
FROM task_event
WHERE activity NOT IN (
    'created', 'assigned', 'in_progress', 'done', 'closed', 'cancelled',
    'escalated_warn_to_crit', 'auto_closed'
);

SELECT COUNT(*) AS bad_task_statuses
FROM maintenance_task
WHERE status NOT IN ('created', 'assigned', 'in_progress', 'done', 'closed', 'cancelled')
   OR priority NOT IN ('planned', 'urgent');

-- 3. Валидность: нечисловые/нефизичные значения и немонотонные моточасы
SELECT COUNT(*) AS negative_values
FROM measurement
WHERE parameter IN ('pressure_discharge', 'pressure_inlet', 'temperature_mud', 'temperature_bearing', 'temperature_reducer', 'vibration', 'stroke_rate', 'compensator_pressure', 'lube_pressure', 'level_doliv', 'current_motor', 'power_kw', 'motor_hours') AND value < 0;

WITH ordered AS (
    SELECT equipment_id, measured_at, value,
           LAG(value) OVER (
               PARTITION BY equipment_id ORDER BY measured_at, id
           ) AS prev_value
    FROM measurement
    WHERE parameter = 'motor_hours'
)
SELECT COUNT(*) AS non_monotonic
FROM ordered
WHERE prev_value IS NOT NULL AND value < prev_value;

-- 4. Уникальность: серийные номера и открытые задачи
SELECT serial_no, COUNT(*) AS cnt
FROM equipment
GROUP BY serial_no
HAVING COUNT(*) > 1;

SELECT equipment_id, parameter, COUNT(*) AS cnt
FROM maintenance_task
WHERE status IN ('created', 'assigned', 'in_progress', 'done')
GROUP BY equipment_id, parameter
HAVING COUNT(*) > 1;

-- 5. Своевременность: устаревшие последние измерения (порог 60 с; для демо — 300 с)
WITH latest AS (
    SELECT equipment_id, parameter, MAX(measured_at) AS last_at
    FROM measurement
    GROUP BY equipment_id, parameter
)
SELECT equipment_id, parameter, last_at
FROM latest
WHERE (julianday('now') - julianday(last_at)) * 86400.0 > 60;

SELECT COUNT(*) AS future_measurements
FROM measurement
WHERE julianday(measured_at) > julianday('now');

-- 6. Согласованность задач
SELECT id AS closed_without_fields
FROM maintenance_task
WHERE status IN ('closed', 'cancelled')
  AND (closed_at IS NULL OR closed_reason IS NULL);

SELECT id AS open_with_closed_fields
FROM maintenance_task
WHERE status IN ('created', 'assigned', 'in_progress', 'done')
  AND (closed_at IS NOT NULL OR closed_reason IS NOT NULL);

SELECT id AS bad_closed_reason
FROM maintenance_task
WHERE (status = 'closed' AND closed_reason NOT IN ('auto_ok', 'manual'))
   OR (status = 'cancelled' AND closed_reason NOT IN ('cancelled', 'stale_restart'));

-- 7. Ссылочная целостность (orphan-записи)
SELECT COUNT(*) AS orphan_events
FROM task_event e
LEFT JOIN maintenance_task t ON t.id = e.task_id
WHERE t.id IS NULL;

SELECT COUNT(*) AS orphan_passports
FROM passport p
LEFT JOIN equipment e ON e.id = p.equipment_id
WHERE e.id IS NULL;

-- 8. Event log: первое событие и завершение кейса
WITH ranked AS (
    SELECT task_id, activity,
           ROW_NUMBER() OVER (PARTITION BY task_id ORDER BY ts, id) AS rn
    FROM task_event
)
SELECT task_id
FROM ranked
WHERE rn = 1 AND activity <> 'created';

SELECT t.id AS closed_without_event
FROM maintenance_task t
WHERE t.status = 'closed'
  AND NOT EXISTS (
      SELECT 1 FROM task_event e
      WHERE e.task_id = t.id AND e.activity IN ('closed', 'auto_closed')
  );

SELECT t.id AS cancelled_without_event
FROM maintenance_task t
WHERE t.status = 'cancelled'
  AND NOT EXISTS (
      SELECT 1 FROM task_event e
      WHERE e.task_id = t.id AND e.activity = 'cancelled'
  );

SELECT COUNT(*) AS events_before_task_created
FROM task_event e
JOIN maintenance_task t ON t.id = e.task_id
WHERE julianday(e.ts) < julianday(t.created_at);
```

---

## 10. Примеры pytest-проверок

Существующие проверки: `tests/test_models.py` (T-M1..T-M5), `tests/test_seed.py`
(T-SEED1..T-SEED5), `tests/test_monitoring.py` (T-MON0..T-MON14),
`tests/test_process.py` (T-P1..T-P10), `tests/test_retention.py` (T-RET1..T-RET5),
`tests/test_api.py`, `tests/test_web.py` (исторически 114 тестов на этапе 8.3;
актуальное число тестов — по выводу `pytest -q`). Ниже —
шаблоны DQ-проверок при развитии пилота:

```python
from sqlalchemy import func, select

from app.models import MaintenanceTask, Measurement


def test_measurement_parameter_is_known(db_session):
    unknown = db_session.scalar(
        select(func.count())
        .select_from(Measurement)
        .where(Measurement.parameter.not_in(["pressure_discharge", "pressure_inlet", "temperature_mud", "temperature_bearing", "temperature_reducer", "vibration", "stroke_rate", "compensator_pressure", "lube_pressure", "level_doliv", "current_motor", "power_kw", "motor_hours"]))
    )
    assert unknown == 0


def test_single_open_task_per_equipment_parameter(db_session):
    duplicates = db_session.execute(
        select(MaintenanceTask.equipment_id, MaintenanceTask.parameter)
        .where(MaintenanceTask.status.in_(["created", "assigned", "in_progress", "done"]))
        .group_by(MaintenanceTask.equipment_id, MaintenanceTask.parameter)
        .having(func.count() > 1)
    ).all()
    assert duplicates == []


def test_non_monotonic_motor_hours_absent(db_session):
    rows = db_session.execute(
        select(Measurement.equipment_id, Measurement.value)
        .where(Measurement.parameter == "motor_hours")
        .order_by(Measurement.equipment_id, Measurement.measured_at, Measurement.id)
    ).all()
    previous: dict[int, float] = {}
    for equipment_id, value in rows:
        if equipment_id in previous:
            assert value >= previous[equipment_id]
        previous[equipment_id] = value
```

API-валидность проверяется существующими тестами `POST /api/measurements`
(неизвестный параметр — `422`, будущее `measured_at` — `422`, отсутствующее
оборудование — `404`, без ключа — `401`) и `PATCH /api/tasks/{id}`
(недопустимый переход — `409`).

---

## 11. Ссылки

- [docs/SPEC.md](SPEC.md) §3 (модель данных), §4.7 (требования к данным).
- [docs/DATA_DICTIONARY.md](DATA_DICTIONARY.md) — поля, типы, примеры, справочники.
- [docs/DATA_GOVERNANCE.md](DATA_GOVERNANCE.md) — роли, процессы, lineage, data contract.
- [docs/PROCESS_MINING_SPEC.md](PROCESS_MINING_SPEC.md) — event log, DDL, пересборка, метрики.
- [docs/TEST_SCENARIOS.md](TEST_SCENARIOS.md) — ПМИ и UAT.
- [docs/DECISIONS.md](DECISIONS.md) — ADR-004, ADR-013, ADR-016, ADR-017, ADR-020, ADR-021, ADR-024, ADR-026.
- [docs/internal/PROGRESS.md](internal/PROGRESS.md) — фактические проверки этапов.