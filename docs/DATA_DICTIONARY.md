# Data Dictionary — словарь данных «Цифровая буровая»

**Статус:** рабочая версия 0.1 (Этап 8.6) · **Дата:** 2026-12-20
**Область:** физическая схема SQLite MVP (`app/models/*.py`), Pydantic-схемы
(`app/schemas/*.py`), справочники кодов и связь с диаграммами/API. Данные синтетические.

> Словарь данных — единое описание полей, типов, обязательности, ограничений и
> примеров. При расхождении кода и документа источником истины по требованиям
> является [SPEC.md](SPEC.md); по event log — [PROCESS_MINING_SPEC.md](PROCESS_MINING_SPEC.md).
> Изменения структуры — через ADR ([DECISIONS.md](DECISIONS.md)) и обновление этого
> словаря. Связанные документы: [DATA_QUALITY.md](DATA_QUALITY.md),
> [DATA_GOVERNANCE.md](DATA_GOVERNANCE.md), [DIAGRAMS.md](DIAGRAMS.md), [API.md](API.md).

---

## 1. Общие соглашения

| Соглашение | Значение |
|---|---|
| СУБД MVP | SQLite (`data/demo.db`), SQLAlchemy 2.0 (`Mapped[]`, `mapped_column`), Pydantic v2 (`from_attributes=True`) |
| Коды и язык | Коды параметров/статусов/приоритетов/активностей — латиницей; русские подписи — только в UI (`app/web/labels.py`), не в БД и API |
| Время | Все моменты времени — UTC (`utcnow()`); SQLite хранит без смещения, код нормализует через `as_utc()`; API сериализует ISO-8601 с суффиксом `Z` (`iso_utc`) |
| `NOT NULL` | Жёсткое ограничение БД; дополнительно DQ контролирует непустые строки |
| `nullable` | Поле может быть `NULL`; в Pydantic — `T \| None` |
| Суррогатные ключи | `id INTEGER PRIMARY KEY AUTOINCREMENT` во всех таблицах |
| Именование event log | Физическая таблица — `task_event` (`TaskEvent`); логическая модель, DDL/BI и выгрузка — `task_events` (одна сущность, см. [PROCESS_MINING_SPEC](PROCESS_MINING_SPEC.md) §5) |

---

## 2. Обзор таблиц и связей

| Таблица | ORM-модель | Связи | Публичная Pydantic-схема | Где используется |
|---|---|---|---|---|
| `rig` | `Rig` | 1 → N `equipment` | нет (косвенно `EquipmentOut.rig_id`) | ER, автосед, привязка оборудования к БУ |
| `equipment` | `Equipment` | N → 1 `rig`; 1 → 1 `passport`; 1 → N `maintenance_history`, `measurement`, `maintenance_task` | `EquipmentOut`, `EquipmentStatusOut` | API, дашборд, карточка |
| `passport` | `DigitalPassport` | 1 → 1 `equipment` (FK `UNIQUE`) | `PassportOut` | API `/passport`, карточка |
| `maintenance_history` | `MaintenanceHistory` | N → 1 `equipment` | `HistoryOut` (внутри `PassportOut.history`) | Карточка, паспорт |
| `regulation` | `Regulation` | логическая связь по `(equipment_type, parameter)` | нет (внутренняя) | `monitoring.find_regulation` |
| `measurement` | `Measurement` | N → 1 `equipment` | `MeasurementCreate` (вход), `MeasurementOut` (выход) | API измерений, график, `monitoring`, retention |
| `maintenance_task` | `MaintenanceTask` | N → 1 `equipment`; 1 → N `task_event` | `TaskCreate`, `TaskUpdate`, `TaskOut` | API задач, дашборд, `process_analytics` |
| `task_event` | `TaskEvent` | N → 1 `maintenance_task` | `TransitionOut` / `ProcessSummaryOut` (агрегаты), CSV | Process mining, карточка «Процесс ТО» |
| `status_event` | `StatusEvent` | N → 1 `equipment` | нет (внутренняя) | Журнал переходов статуса параметра (`ok`/`warn`/`crit`) |

ER-диаграмма — [DIAGRAMS.md](DIAGRAMS.md) §4 и §8 (event log). Индексы:
`ix_measurement_eq_time (equipment_id, measured_at)`,
`ix_measurement_measured_at (measured_at)`,
`ix_task_eq_param_status (equipment_id, parameter, status)`,
`ix_task_event_task_ts (task_id, ts)`,
`ix_status_event_eq_param_ts (equipment_id, parameter, ts)`.

---

## 3. Таблица `rig` — буровая установка

ORM: `app/models/rig.py`, класс `Rig`.

| Поле | Тип (SQLite / Pydantic) | Обязательность | Описание | Ограничения | Пример |
|---|---|---|---|---|---|
| `id` | `INTEGER` / `int` (ORM) | Да, PK | Суррогатный идентификатор буровой | `PRIMARY KEY AUTOINCREMENT` | `1` |
| `name` | `VARCHAR(200)` / `str` (ORM) | Да (`NOT NULL`) | Наименование буровой установки | Длина до 200; непустая строка (DQ) | `БУ Северная-7` |

---

## 4. Таблица `equipment` — оборудование

ORM: `app/models/equipment.py`, класс `Equipment`. Pydantic: `EquipmentOut`,
`EquipmentStatusOut` (`app/schemas/equipment.py`).

| Поле | Тип (SQLite / Pydantic) | Обязательность | Описание | Ограничения | Пример |
|---|---|---|---|---|---|
| `id` | `INTEGER` / `int` | Да, PK | Суррогатный идентификатор единицы оборудования | `PRIMARY KEY AUTOINCREMENT` | `1` |
| `model` | `VARCHAR(200)` / `str` | Да (`NOT NULL`) | Модель насоса | Длина до 200; непустая строка (DQ) | `УНБТ-950L` |
| `serial_no` | `VARCHAR(100)` / `str` | Да (`NOT NULL`) | Заводской серийный номер; бизнес-ключ оборудования | Длина до 100; уникальность контролируется DQ (в БД `UNIQUE` нет) | `SN-001` |
| `install_date` | `DATE` / `date` | Да (`NOT NULL`) | Дата ввода в эксплуатацию | ISO-дата `YYYY-MM-DD` | `2024-05-01` |
| `type` | `VARCHAR(50)` / `str` | Да (`NOT NULL`) | Тип оборудования; связывает с `regulation.equipment_type` | В синтетике MVP — `mud_pump`, `charge_pump`, `aux_pump`; регламент валидируется по типам оборудования при севе; допускаются иные типы | `mud_pump` |
| `role` | `VARCHAR(50)` / `str \| None` | Нет (`nullable`) | Роль единицы в насосном блоке | `main` (буровой), `charge` (питающий), `aux` (вспомогательный); в `EquipmentOut.role` | `main` |
| `rig_id` | `INTEGER` / `int` | Да (`NOT NULL`) | Ссылка на буровую установку | `FK → rig.id`, `ON DELETE CASCADE` | `1` |
| `site` | `VARCHAR(200)` / `str` | Да (`NOT NULL`) | Название площадки/объекта (дублирует для отчётности) | Длина до 200; непустая строка (DQ) | `БУ Северная-7` |
| `status` (расчётное) | — / `str` | В `EquipmentOut` по умолчанию `"unknown"` | Статус светофора; **не хранится** в `equipment`, вычисляется `services/monitoring.py` | `ok / warn / crit / unknown` | `ok` |

---

## 5. Таблица `passport` — цифровой паспорт

ORM: `app/models/equipment.py`, класс `DigitalPassport` (`__tablename__ = "passport"`).
Pydantic: `PassportOut` (`inventory_no`, `pdf_manual_url`, `history`).

| Поле | Тип (SQLite / Pydantic) | Обязательность | Описание | Ограничения | Пример |
|---|---|---|---|---|---|
| `id` | `INTEGER` / в ответе не выводится | Да, PK | Суррогатный идентификатор паспорта | `PRIMARY KEY AUTOINCREMENT` | `1` |
| `equipment_id` | `INTEGER` / в ответе не выводится | Да (`NOT NULL`) | Ссылка на оборудование; связь 1:1 | `FK → equipment.id`, `ON DELETE CASCADE`, **`UNIQUE`** | `1` |
| `inventory_no` | `VARCHAR(100)` / `str` | Да (`NOT NULL`) | Инвентарный номер | Длина до 100; непустая строка (DQ) | `INV-001` |
| `pdf_manual_url` | `VARCHAR(500)` / `str \| None` | Нет (`nullable`) | Путь/URL PDF-руководства | Длина до 500; в синтетике — `/static/manuals/pump_unbt950.pdf` (также `pump_de250.pdf`, `pump_shn150.pdf`); отсутствие → кнопка руководства неактивна | `/static/manuals/pump_unbt950.pdf` |

---

## 6. Таблица `maintenance_history` — история ТО

ORM: `app/models/history.py`, класс `MaintenanceHistory`.
Pydantic: `HistoryOut` (вложен в `PassportOut.history`).

| Поле | Тип (SQLite / Pydantic) | Обязательность | Описание | Ограничения | Пример |
|---|---|---|---|---|---|
| `id` | `INTEGER` / `int` (ORM) | Да, PK | Суррогатный идентификатор записи | `PRIMARY KEY AUTOINCREMENT` | `1` |
| `equipment_id` | `INTEGER` / `int` (ORM) | Да (`NOT NULL`) | Ссылка на оборудование | `FK → equipment.id`, `ON DELETE CASCADE` | `1` |
| `date` | `DATE` / `date` | Да (`NOT NULL`) | Дата события обслуживания | ISO-дата; в синтетике задаётся как `days_ago`, при севе — UTC-сегодня минус `days_ago` | `2024-07-15` |
| `type` | `VARCHAR(200)` / `str` | Да (`NOT NULL`) | Вид работ/события | Длина до 200; непустая строка (DQ) | `Плановая замена масла` |
| `comment` | `TEXT` / `str \| None` | Нет (`nullable`) | Комментарий | Произвольный текст | `Заменено 20 л, фильтр новый` |

---

## 7. Таблица `regulation` — регламент

ORM: `app/models/regulation.py`, класс `Regulation`. Публичной Pydantic-схемы нет.
Логический ключ — `(equipment_type, parameter)`; `UNIQUE` в БД не задан (контроль DQ).

| Поле | Тип (SQLite / Pydantic) | Обязательность | Описание | Ограничения | Пример |
|---|---|---|---|---|---|
| `id` | `INTEGER` / `int` (ORM) | Да, PK | Суррогатный идентификатор регламента | `PRIMARY KEY AUTOINCREMENT` | `1` |
| `equipment_type` | `VARCHAR(50)` / `str` | Да (`NOT NULL`) | Тип оборудования, к которому применим регламент | Сопоставляется с `equipment.type`; в синтетике — `mud_pump`, `charge_pump`, `aux_pump` | `mud_pump` |
| `parameter` | `VARCHAR(50)` / `str` | Да (`NOT NULL`) | Код параметра | 13 кодов §11.1 (DQ) | `pressure_discharge` |
| `unit` | `VARCHAR(20)` / `str` | Да (`NOT NULL`) | Единица измерения параметра | `МПа`, `°C`, `мм/с`, `ход/мин`, `%`, `А`, `кВт`, `ч` | `МПа` |
| `warn_min` | `FLOAT` / `float \| None` | Нет (`nullable`) | Нижний предупредительный порог | Для счётчиков (`motor_hours`) и max-only параметров — `null`; сравнение `<` | `20.0` |
| `warn_max` | `FLOAT` / `float` | Да (`NOT NULL`) | Верхний предупредительный порог | Сравнение `>`; для min-only параметров — верхняя граница (`pressure_inlet` 1.0, `lube_pressure` 0.5, `level_doliv` 95) | `26.5` |
| `crit_min` | `FLOAT` / `float \| None` | Нет (`nullable`) | Нижний критический порог | Для счётчиков и max-only параметров — `null`; сравнение `<` | `16.0` |
| `crit_max` | `FLOAT` / `float` | Да (`NOT NULL`) | Верхний критический порог | Сравнение `>` | `28.0` |
| `action` | `TEXT` / `str` | Да (`NOT NULL`) | Действие/формулировка задачи при срабатывании | Непустой текст; для автосозданной задачи попадает в `maintenance_task.type` | `Проверить давление нагнетания и состояние клапанной группы` |
| `interval_hours` | `INTEGER` / `int` | Да (`NOT NULL`, default `0`) | Интервал регламентных работ, ч | Для `motor_hours` — `500`; иначе `0` | `0` |

---

## 8. Таблица `measurement` — измерение

ORM: `app/models/measurement.py`, класс `Measurement`.
Pydantic: `MeasurementCreate` (вход), `MeasurementOut` (выход).

| Поле | Тип (SQLite / Pydantic) | Обязательность | Описание | Ограничения | Пример |
|---|---|---|---|---|---|
| `id` | `INTEGER` / `int` | Да, PK | Суррогатный идентификатор измерения | `PRIMARY KEY AUTOINCREMENT` | `101` |
| `equipment_id` | `INTEGER` / `int` | Да (`NOT NULL`) | Ссылка на оборудование | `FK → equipment.id`, `ON DELETE CASCADE`; в API отсутствие оборудования → `404` | `1` |
| `parameter` | `VARCHAR(50)` / `ParameterCode` (вход), `str` (выход) | Да (`NOT NULL`) | Код параметра | `ParameterCode` — 13 кодов §11.1; иное → `422`; в БД `CHECK` нет | `pressure_discharge` |
| `value` | `FLOAT` / `float` | Да (`NOT NULL`) | Значение измерения | Число; диапазон в API/БД не блокируется, контролируется DQ | `24.5` |
| `measured_at` | `DATETIME` (UTC) / `datetime` (вход), ISO-строка `...Z` (выход) | Да (`NOT NULL`, default `utcnow()`) | Момент измерения | В БД UTC без смещения; в API `measured_at` из будущего → `422`; опционален во входе (по умолчанию now UTC) | `2026-12-18T10:15:00Z` |
| `status` (расчётное) | — / `str \| None` в `MeasurementOut` | Нет | Статус значения по регламенту; **не хранится** в `measurement` | `ok / warn / crit / unknown`; возвращается `POST /api/measurements` | `ok` |

---

## 9. Таблица `maintenance_task` — задача на обслуживание

ORM: `app/models/task.py`, класс `MaintenanceTask`.
Pydantic: `TaskCreate`, `TaskUpdate`, `TaskOut`.

| Поле | Тип (SQLite / Pydantic) | Обязательность | Описание | Ограничения | Пример |
|---|---|---|---|---|---|
| `id` | `INTEGER` / `int` | Да, PK | Суррогатный идентификатор задачи | `PRIMARY KEY AUTOINCREMENT` | `7` |
| `equipment_id` | `INTEGER` / `int` | Да (`NOT NULL`) | Ссылка на оборудование | `FK → equipment.id`, `ON DELETE CASCADE`; в API отсутствие → `404` | `1` |
| `parameter` | `VARCHAR(50)` / `ParameterCode` (вход), `str` (выход) | Да (`NOT NULL`) | Параметр, по которому создана задача | Справочник кодов; в автосозданной задаче — `regulation.parameter` | `pressure_discharge` |
| `type` | `VARCHAR(200)` / `str` | Да (`NOT NULL`) | Описание работы | В автосозданной задаче = `regulation.action`; непустая строка (DQ) | `Проверить давление нагнетания и состояние клапанной группы` |
| `priority` | `VARCHAR(20)` / `PriorityCode` (вход), `str` (выход) | Да (`NOT NULL`, default `planned`) | Приоритет | `planned` (`warn`/вручную) или `urgent` (`crit`/эскалация/вручную); default `planned` | `planned` |
| `status` | `VARCHAR(30)` / `TaskStatusCode \| None` (вход `PATCH`), `str` (выход) | Да (`NOT NULL`, default `created`) | Статус жизненного цикла | `created`, `assigned`, `in_progress`, `done`, `closed`, `cancelled`; переходы ограничены `ALLOWED_TRANSITIONS` (иначе `409`); автозакрытие идёт отдельным путём | `created` |
| `comment` | `TEXT` / `str \| None` | Нет (`nullable`) | Комментарий исполнителя/системы | В `PATCH` явный `null` очищает комментарий (`model_fields_set`); автозакрытие/рестарт не затирают существующий комментарий | `Заменён подшипник` |
| `closed_reason` | `VARCHAR(30)` / `str \| None` | Нет (`nullable`) | Причина закрытия/отмены | Заполняется вместе с `closed_at`: `auto_ok`, `manual`, `cancelled`, `stale_restart` | `auto_ok` |
| `created_at` | `DATETIME` (UTC) / ISO-строка `...Z` | Да (`NOT NULL`, default `utcnow()`) | Момент создания задачи | UTC; в API сериализуется с `Z` | `2026-12-18T10:00:00Z` |
| `closed_at` | `DATETIME` (UTC) / ISO-строка `...Z \| None` | Нет (`nullable`) | Момент закрытия/отмены | Заполняется при `closed`/`cancelled` (включая автозакрытие и `stale_restart`) | `2026-12-18T10:20:00Z` |

---

## 10. Таблица `task_event` (логически `task_events`) — event log

ORM: `app/models/event.py`, класс `TaskEvent` (`__tablename__ = "task_event"`).
Назначение — журнал событий жизненного цикла задачи для process mining
([PROCESS_MINING_SPEC.md](PROCESS_MINING_SPEC.md)). Специальной Pydantic-схемы строки
нет; агрегаты отдаёт `ProcessSummaryOut`/`TransitionOut`, строки экспортируются в CSV.

| Поле | Тип (SQLite / Pydantic) | Обязательность | Описание | Ограничения | Пример |
|---|---|---|---|---|---|
| `id` | `INTEGER` / `int` (ORM) | Да, PK | Суррогатный идентификатор события | `PRIMARY KEY AUTOINCREMENT`; используется для стабильного порядка `(ts, id)` | `15` |
| `task_id` | `INTEGER` / `int` (ORM) | Да (`NOT NULL`) | Ссылка на задачу; логически `case_id` | `FK → maintenance_task.id`, `ON DELETE CASCADE` | `7` |
| `ts` | `DATETIME` (UTC) / `datetime` (ORM), в CSV — `timestamp` ISO `...Z` | Да (`NOT NULL`, default `utcnow()`) | Момент события | UTC; порядок событий кейса — по `(ts, id)`; не раньше `maintenance_task.created_at` (DQ) | `2026-12-18T10:00:00Z` |
| `activity` | `VARCHAR(40)` / `str` | Да (`NOT NULL`) | Код активности (шаг процесса) | См. справочник активностей; в БД `CHECK` нет | `created` |
| `actor` | `VARCHAR(50)` / `str` | Да (`NOT NULL`, default `system`) | Источник события | `system` (monitoring/автозакрытие/рестарт) или `api` (POST/PATCH задач) | `system` |
| `details` | `TEXT` / `str \| None` | Нет (`nullable`) | Контекст события | Например `priority=urgent`, `closed_reason=auto_ok`, `planned -> urgent` | `priority=urgent` |
| `case_id` (логическое) | — / в CSV `int` | Да (через JOIN) | Идентификатор кейса = `task_id` | Не хранится отдельным полем; в CSV/выгрузке `case_id` | `7` |
| `equipment_id`, `parameter` (логические) | — / в CSV `int`, `str` | Да (через JOIN) | Оборудование и параметр задачи | Берутся из `maintenance_task` JOIN по `task_id`; не дублируются в таблице (исключает расхождение) | `1`, `pressure_discharge` |

### 10.1. Таблица `status_event` — журнал смены статусов параметров

ORM: `app/models/event.py`, класс `StatusEvent` (`__tablename__ = "status_event"`).
Запись только при переходе статуса параметра (`ok → warn`, `warn → crit`,
`crit → ok` и т.д.) в `services/monitoring.py` через `services/event_log.py::log_status_event`;
событие пишется раньше события `created` задачи.

| Поле | Тип (SQLite / Pydantic) | Обязательность | Описание | Ограничения | Пример |
|---|---|---|---|---|---|
| `id` | `INTEGER` / `int` (ORM) | Да, PK | Суррогатный идентификатор события | `PRIMARY KEY AUTOINCREMENT` | `1` |
| `equipment_id` | `INTEGER` / `int` (ORM) | Да (`NOT NULL`) | Ссылка на оборудование | `FK → equipment.id`, `ON DELETE CASCADE` | `1` |
| `parameter` | `VARCHAR(50)` / `str` | Да (`NOT NULL`) | Код параметра | Из справочника кодов параметров | `pressure_discharge` |
| `status` | `VARCHAR(20)` / `str` | Да (`NOT NULL`) | Новый статус параметра | `ok`, `warn`, `crit` | `crit` |
| `ts` | `DATETIME` (UTC) / `datetime` (ORM) | Да (`NOT NULL`, default `utcnow()`) | Момент события (время измерения) | UTC; не позже события `created` задачи | `2026-12-18T10:00:00Z` |
| `actor` | `VARCHAR(50)` / `str` | Да (`NOT NULL`, default `system`) | Источник события | `system` | `system` |
| `details` | `TEXT` / `str \| None` | Нет (`nullable`) | Переход статуса | Например `ok->crit` | `warn->crit` |

---

## 11. Справочники кодов

### 11.1. Коды параметров

| Код | Русская подпись UI | Единица | Назначение | Пример значения |
|---|---|---|---|---|
| `pressure_discharge` | Давление нагнетания | МПа | Давление на выходе насоса | `24.5` |
| `pressure_inlet` | Давление на входе | МПа | Давление на приёме бурового насоса | `0.55` |
| `temperature_mud` | Температура раствора | °C | Температура бурового раствора на приёме | `42.0` |
| `temperature_bearing` | Температура подшипников | °C | Температура подшипников насоса | `58.2` |
| `temperature_reducer` | Температура редуктора | °C | Температура масла/корпуса редуктора | `55.0` |
| `vibration` | Вибрация | мм/с | Вибрация насоса | `4.1` |
| `stroke_rate` | Частота ходов | ход/мин | Частота двойных ходов поршня | `110.0` |
| `compensator_pressure` | Пневмокомпенсатор | МПа | Давление в пневмокомпенсаторе | `3.2` |
| `lube_pressure` | Давление смазки | МПа | Давление в системе смазки | `0.30` |
| `level_doliv` | Уровень долива | % | Уровень в баке долива | `75.0` |
| `current_motor` | Ток привода | А | Ток двигателя привода насоса | `98.0` |
| `power_kw` | Мощность | кВт | Мощность привода насоса | `820.0` |
| `motor_hours` | Моточасы | ч | Наработка; в синтетике растёт монотонно | `1250.0` |

Распределение по типам оборудования: `mud_pump` — все 13 кодов; `charge_pump` —
`pressure_discharge`, `temperature_bearing`, `vibration`, `motor_hours`,
`current_motor`, `power_kw` (6); `aux_pump` — `pressure_discharge`,
`temperature_bearing`, `vibration`, `motor_hours`, `current_motor` (5).
Всего 24 регламента (13 / 6 / 5).

Источник кодов в API: `ParameterCode` (`app/schemas/common.py`). В БД — поле
`parameter`; в UI — `PARAMETER_LABELS` / `PARAMETER_ORDER` (`app/web/labels.py`),
метаданные дашборда — JSON `#parameter-meta` (`app/templates/dashboard.html`).

### 11.2. Статусы задачи

| Код | Русская подпись UI | Смысл | Допустимые переходы (пользовательские) |
|---|---|---|---|
| `created` | Создана | Задача создана автоматически или вручную | → `assigned` |
| `assigned` | Назначена | Назначен исполнитель | → `in_progress` |
| `in_progress` | В работе | Исполнитель приступил | → `done`, → `cancelled` |
| `done` | Выполнена | Работы выполнены | → `closed` |
| `closed` | Закрыта | Закрыта вручную (`manual`) или автоматически (`auto_ok`) | конечный статус |
| `cancelled` | Отменена | Отменена вручную (`cancelled`) или при рестарте (`stale_restart`) | конечный статус |

### 11.3. Приоритеты

| Код | Русская подпись UI | Когда назначается |
|---|---|---|
| `planned` | Плановая | `warn`, ручное создание по умолчанию, понижение невозможно из `urgent` автоматически |
| `urgent` | Срочная | `crit`, эскалация `warn → crit` (или ручной `PATCH`), ручное создание с `urgent` |

### 11.4. Причины закрытия (`closed_reason`)

| Код | Статус задачи | Когда используется |
|---|---|---|
| `auto_ok` | `closed` | Автозакрытие после `AUTO_CLOSE_K` (default 3) последних подряд `ok`; событие `auto_closed` |
| `manual` | `closed` | Ручной переход `done → closed` через `PATCH /api/tasks/{id}` |
| `cancelled` | `cancelled` | Ручной переход `in_progress → cancelled` через `PATCH /api/tasks/{id}` |
| `stale_restart` | `cancelled` | Закрытие осиротевшей открытой задачи при старте, если последнее измерение устарело (ADR-013); событие `cancelled` |

### 11.5. Статусы оборудования и параметров (светофор)

| Код | Русская подпись UI | Правило |
|---|---|---|
| `ok` | Норма | Значение внутри зоны `warn` (и не `crit`) |
| `warn` | Предупреждение | Вне `warn_min/warn_max`, но не `crit` |
| `crit` | Критично | Вне `crit_min/crit_max` |
| `unknown` | Нет данных | Нет измерения, последнее старше эффективного порога свежести (60 с / 300 с в `DEMO_MODE`), либо нет регламента |

Итоговый статус оборудования — худший из статусов параметров: `crit > warn > unknown > ok`.
Это расчётные значения; в таблицах не хранятся.

### 11.6. Коды активностей event log

| Код активности | Русская подпись UI | Кто/когда пишет | Статус задачи после события |
|---|---|---|---|
| `created` | Создана | `monitoring` (автосоздание), `POST /api/tasks`, ручное создание | `created` |
| `assigned` | Назначена | `PATCH /api/tasks/{id}` | `assigned` |
| `in_progress` | В работе | `PATCH /api/tasks/{id}` | `in_progress` |
| `done` | Выполнена | `PATCH /api/tasks/{id}` | `done` |
| `closed` | Закрыта | `PATCH /api/tasks/{id}` (ручное закрытие, `closed_reason=manual`) | `closed` |
| `cancelled` | Отменена | `PATCH /api/tasks/{id}` (`cancelled`) или `close_stale_tasks` (`stale_restart`) | `cancelled` |
| `escalated_warn_to_crit` | Эскалация | `monitoring` при `planned → urgent` или ручной `PATCH` приоритета | не меняется, меняется `priority` |
| `auto_closed` | Автозакрыта | `monitoring` после K подряд `ok` (`closed_reason=auto_ok`) | `closed` |

Примечание: `crit_measurement` — внешний триггер (критическое измерение), отдельной
строкой в `task_event` в MVP не пишется; переход статуса параметра фиксируется в
`status_event` (только при смене статуса), а его эффект в задаче — событиями `created`
или `escalated_warn_to_crit` ([PROCESS_MINING_SPEC](PROCESS_MINING_SPEC.md) §3–§4).

### 11.7. Прочие значения

| Поле | Допустимые значения в синтетике MVP | Примечание |
|---|---|---|
| `equipment.type` / `regulation.equipment_type` | `mud_pump`, `charge_pump`, `aux_pump` | Регламенты валидируются по типам оборудования при севе; 24 регламента (13 / 6 / 5) |
| `equipment.role` | `main`, `charge`, `aux` (nullable) | Роль единицы в насосном блоке; русские подписи — `ROLE_LABELS` |
| `regulation.unit` | `МПа`, `°C`, `мм/с`, `ход/мин`, `%`, `А`, `кВт`, `ч` | Соответствует параметру |
| `task_event.actor` | `system`, `api` | Значение по умолчанию — `system` |

### 11.8. Справочник диаметров поршня (`data/synthetic/pump_piston_table.json`)

Не таблица БД, а синтетический JSON-справочник для UI-блока «Диаметр поршня и давление»
на карточке `/equipment/{id}` (`app/web/dashboard.py::_piston_table`, фильтр `pressure`).

| Поле / ключ | Тип | Описание | Пример |
|---|---|---|---|
| `schema` | int | Версия формата справочника | `1` |
| `description`, `sources` | str / list[str] | Назначение и список документов-источников | `Руководство по эксплуатации УНБТ-950L / УНБТ-950L2 (табл. 1)` |
| `units.<key>.label` | str | Подпись семейства моделей (`unbt_950l`, `unbt_1180l1`) | `УНБТ-950L / УНБТ-950L2` |
| `units.<key>.aliases` | list[str] | Модели оборудования, к которым применим справочник | `["УНБТ-950L", "УНБТ-950L2"]` |
| `units.<key>.source` | str | Документ-источник (нейтральная подпись, см. `docs/SOURCES.md`) | `руководство по эксплуатации УНБТ-950L (данные производителя), см. docs/SOURCES.md` |
| `units.<key>.default_diameter_mm` | int | Диаметр, выбранный в селекторе по умолчанию | `150` |
| `units.<key>.rows[].diameter_mm` | int | Диаметр поршня, мм | `130…190` (УНБТ-950L), `140…190` (УНБТ-1180L1) |
| `units.<key>.rows[].limit_pressure_mpa` | float | Предельное давление насоса, МПа | `28.0` |
| `units.<key>.rows[].kp_pressure_mpa` | float | Давление настройки КП 50-400, МПа | `30.6` |

Источники: руководство по эксплуатации УНБТ-950L / УНБТ-950L2 (табл. 1) и дублирующая
паспортная спецификация УНБТ-950L / УНБТ-950L2 (разд. 3) — `unbt_950l` (7 строк, 190→130 мм);
руководство по эксплуатации УНБТ-1180L1 / УНБТ-1180L2 (табл. 1) — `unbt_1180l1` (6 строк, 190→140 мм).
Полные тексты документов в публичный репозиторий не включены, см. [SOURCES.md](SOURCES.md).
Для Derrick Premium 250 (`charge_pump`) и ШН-150 (`aux_pump`) блок помечается
«не применимо»; в API и таблицах БД справочник не дублируется.

---

## 12. Связь с API и диаграммами

| Эндпоинт / интерфейс | Таблицы | Схемы / формат | Документ |
|---|---|---|---|
| `GET /api/equipment`, `GET /api/equipment/{id}` | `equipment`, `passport`, `maintenance_history`, `measurement`, `regulation` (+ расчёт статуса) | `EquipmentOut` | [API.md](API.md) |
| `GET /api/equipment/{id}/passport` | `equipment`, `passport`, `maintenance_history` | `PassportOut`, `HistoryOut` | [API.md](API.md) |
| `GET /api/equipment/{id}/measurements?from=&to=&limit=` | `measurement` | `MeasurementOut` | [API.md](API.md) |
| `POST /api/measurements` | `measurement` → `maintenance_task` → `task_event` | `MeasurementCreate` → `MeasurementOut` | [API.md](API.md) |
| `GET /api/tasks`, `POST /api/tasks`, `PATCH /api/tasks/{id}` | `maintenance_task`, `task_event` | `TaskOut`, `TaskCreate`, `TaskUpdate` | [API.md](API.md) |
| `GET /api/dashboard/status` | `equipment`, `measurement`, `regulation` | `EquipmentStatusOut` | [API.md](API.md) |
| `GET /api/process/summary` | `maintenance_task`, `task_event` | `ProcessSummaryOut`, `TransitionOut` | [API.md](API.md), [PROCESS_MINING_SPEC.md](PROCESS_MINING_SPEC.md) §8 |
| `GET /api/process/export.csv` | `task_event` JOIN `maintenance_task` | CSV: `case_id, activity, timestamp, task_id, equipment_id, parameter` | [PROCESS_MINING_SPEC.md](PROCESS_MINING_SPEC.md) §8.2 |
| UI `/dashboard`, `/equipment/{id}`, HTMX-фрагменты | все основные таблицы | HTML/JSON-фрагменты | [DIAGRAMS.md](DIAGRAMS.md) §5–§10 |

---

## 13. Ссылки

- [docs/SPEC.md](SPEC.md) — требования и модель данных (§3, §4.7).
- [docs/DATA_QUALITY.md](DATA_QUALITY.md) — правила качества и SQL/pytest-проверки.
- [docs/DATA_GOVERNANCE.md](DATA_GOVERNANCE.md) — роли, домены, lineage, data contract.
- [docs/PROCESS_MINING_SPEC.md](PROCESS_MINING_SPEC.md) — event log, DDL, метрики.
- [docs/DIAGRAMS.md](DIAGRAMS.md) — ER-диаграммы и потоки.
- [docs/API.md](API.md) — контракты и примеры запросов.
- [docs/DECISIONS.md](DECISIONS.md) — ADR-001, ADR-006, ADR-016, ADR-017, ADR-020, ADR-021, ADR-024, ADR-026.