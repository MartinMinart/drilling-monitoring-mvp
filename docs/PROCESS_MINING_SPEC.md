# Спецификация process mining и event log — «Цифровая буровая»

**Статус:** рабочая версия 0.1 (Этап 8.2), обезличенно, без упоминания конкретных
компаний и вендоров. **Дата:** 2026-12-18.

**Область:** мониторинг насосного блока буровой установки (БУ Северная-7:
2 буровых УНБТ-950L, 2 питающих Derrick Premium 250, 1 вспомогательный ШН-150;
13 параметров, 24 регламента), процесс технического обслуживания и ремонта (ТОиР).
Данные синтетические.

**Связанные решения:** ADR-016 (event log `task_event` в MVP), ADR-021 (retention
720 ч в `DEMO_MODE`), ADR-022 (настоящая спецификация), ADR-023 (паспорт проекта).

> Терминология модели: физическая таблица в коде — `task_event`; в логической
> модели, BI-запросах и DDL ниже используется имя `task_events` (множественное
> число). Это одна и та же сущность; `case_id = task_id`. См. раздел 5.

---

## 1. Основные понятия

| Термин | Определение | В проекте |
|---|---|---|
| Event log | Журнал событий: упорядоченный по времени набор записей о шагах процесса | Таблица `task_event`; каждая строка — событие жизненного цикла задачи ТО |
| Case ID | Идентификатор экземпляра процесса (кейса) | `task_id` задачи `maintenance_task`; в выгрузке — `case_id` |
| Activity | Шаг/действие процесса в кейсе | Код из `app/models/event.py`: `created`, `assigned`, `in_progress`, `done`, `closed`, `cancelled`, `escalated_warn_to_crit`, `auto_closed` |
| Timestamp | Момент события в UTC | `task_event.ts` (UTC); в CSV — ISO-8601 с `Z` |
| Process mining | Анализ фактического процесса по event log: метрики, переходы, отклонения | `app/services/process_analytics.py`, `GET /api/process/*`, карточка «Процесс ТО» |
| Conformance checking | Сверка фактического поведения с эталонной моделью | Эталон — автомат статусов задачи; в MVP не реализовано, фаза 2 |
| Process map | Карта переходов между активностями с частотами и длительностями | В MVP — агрегат `top_transitions` (топ-10 переходов) |
| Variant | Вариант прохождения кейса (последовательность активностей) | В MVP явно не выделяется; вычисляется по event log, фаза 2 |
| Bottleneck | Узкое место: переход или стадия с наибольшей длительностью/частотой | Кандидат — переходы с большой `median_minutes`; в MVP справочно |
| Rework | Повторное выполнение шага или возврат в предыдущий статус | В MVP не считается; статусная модель не допускает обратных переходов, фаза 2 |
| Throughput | Пропускная способность: число завершённых кейсов за период | В MVP не рассчитывается, фаза 2 |
| Cycle time | Время от старта до завершения кейса | Для закрытых задач — `closed_at - created_at`; медиана = MTTR |
| Lead time | Полное время ожидания и выполнения с точки зрения заказчика | В MVP не рассчитывается отдельно; фаза 2 (включая ожидание до создания задачи) |
| MTTR | Mean Time To Repair; в проекте — медиана времени закрытия задачи | `mttr_minutes` в `GET /api/process/summary` |

---

## 2. Цели и задачи

**Цель:** сделать процесс ТО насосного блока прозрачным и измеримым по фактическому
журналу событий, а не только по итоговым статусам задач.

| Задача | Что измеряем | Результат в MVP |
|---|---|---|
| Прозрачность процесса ТО | Все переходы задачи от создания до закрытия/отмены | Event log `task_event`, карточка «Процесс ТО» |
| Сокращение времени ремонта | MTTR (медиана `closed_at - created_at`) | `mttr_minutes` |
| Эффект автозакрытия | Доля закрытых задач с `closed_reason = auto_ok` | `auto_close_share` |
| Контроль эскалаций | Число событий `escalated_warn_to_crit` | `escalation_count` |
| Контроль просрочки | Открытые задачи старше 60 минут | `open_overdue` |
| Узкие места и отклонения | Частота и медиана длительности переходов | `top_transitions` (топ-10) |
| Обмен с аналитикой | Выгрузка event log | `GET /api/process/export.csv` |

---

## 3. Границы процесса

| Граница | Определение |
|---|---|
| Старт | `task_created` (событие `created`) или внешний триггер `crit_measurement` — критическое измерение, запускающее проверку регламента |
| Конец | `task_closed` (`closed` / `auto_closed`) или `task_cancelled` (`cancelled`) |
| Объект контроля | `MaintenanceTask` (задача на обслуживание); `case_id = task_id` |
| Сквозной идентификатор | `task_id`; для внешних систем допустим естественный ключ `(equipment_id, parameter, created_at)` |
| Входит в периметр | Создание задачи, назначение, взятие в работу, выполнение, закрытие, отмена, эскалация `warn → crit`, автозакрытие после K подряд `ok` |
| Вне периметра MVP | Складские заявки, закупки, трудозатраты, offline-синхронизация планшета, XES/pm4py, conformance checking |

Особенность MVP: `crit_measurement` — внешний триггер, а не отдельная строка
`task_event`. Его влияние отражается событиями `created` (создание задачи) и
`escalated_warn_to_crit` (эскалация уже открытой задачи). В фазе 2 при переходе на
XES/ETL допускается отдельное событие триггера в расширенном журнале.

---

## 4. Шаги (события) процесса

Коды активностей — латиницей (как в API и коде), русские подписи — только в UI
(`app/web/labels.py`).

| Код | Человекочитаемое название | Объект | Условие / источник |
|---|---|---|---|
| `created` | Создана | `MaintenanceTask` | `monitoring.check_regulations` при первом `warn`/`crit` по `(equipment_id, parameter)` или `POST /api/tasks`; `details=priority=...` |
| `assigned` | Назначена | `MaintenanceTask` | `PATCH /api/tasks/{id}` → `assigned` (переход `created → assigned`) |
| `in_progress` | В работе | `MaintenanceTask` | `PATCH /api/tasks/{id}` → `in_progress` (переход `assigned → in_progress`) |
| `done` | Выполнена | `MaintenanceTask` | `PATCH /api/tasks/{id}` → `done` (переход `in_progress → done`) |
| `closed` | Закрыта | `MaintenanceTask` | `PATCH /api/tasks/{id}` → `closed` (переход `done → closed`) |
| `cancelled` | Отменена | `MaintenanceTask` | `PATCH /api/tasks/{id}` → `cancelled` из `in_progress` или закрытие осиротевшей задачи при рестарте (`closed_reason` в `details`) |
| `escalated_warn_to_crit` | Эскалация | `MaintenanceTask` | `monitoring`: `task.priority` меняется `planned → urgent` при `crit`, если задача уже открыта; либо ручной `PATCH` смены приоритета; дубль задачи не создаётся |
| `auto_closed` | Автозакрыта | `MaintenanceTask` | `monitoring`: после `AUTO_CLOSE_K` (по умолчанию 3) подряд `ok`; статус `closed`, `closed_reason=auto_ok`, `details=closed_reason=auto_ok` |
| `crit_measurement` | Критическое измерение | `Measurement` (триггер) | Внешний триггер проверки регламента; в `task_event` отдельной строкой в MVP не пишется, отражается в `created` / `escalated_warn_to_crit` |

Допустимые переходы статусов задачи (автомат `monitoring.STATUS_TRANSITIONS`):
`created → assigned → in_progress → done → closed`; из `in_progress` возможен переход
в `cancelled`. Автозакрытие и закрытие при рестарте выполняются системой, а не
пользователем.

---

## 5. Модель данных

### 5.1. Таблица event log

Физическая таблица `task_event` (SQLAlchemy-модель `TaskEvent`,
`app/models/event.py`):

| Поле | Тип (SQLite) | Null | Назначение |
|---|---|---|---|
| `id` | `INTEGER PK AUTOINCREMENT` | нет | Суррогатный ключ события |
| `task_id` | `INTEGER FK` → `maintenance_task.id` | нет | `case_id`; при удалении задачи события удаляются каскадно |
| `ts` | `DATETIME` | нет | Время события (UTC), по умолчанию `utcnow()` |
| `activity` | `VARCHAR(40)` | нет | Код активности из раздела 4 |
| `actor` | `VARCHAR(50)` | нет | Источник: `system` (monitoring) или `api` (POST/PATCH задач) |
| `details` | `TEXT` | да | Контекст: `priority=...`, `closed_reason=...`, `planned -> urgent` |

Индекс: `ix_task_event_task_ts (task_id, ts)` — выборки по кейсу и времени.

Логическая модель `task_events` из постановки включает `case_id`, `equipment_id`,
`parameter`. В физической таблице MVP поля `equipment_id` и `parameter` не
дублируются: они берутся из `maintenance_task` через `JOIN` по `task_id`. Это
исключает расхождение event log и карточки задачи.

### 5.2. Представление `v_events_maintenance`

Представление — SQL-проекция event log с человекочитаемыми названиями активностей,
данными оборудования и задачи. В коде MVP представление не создаётся: ORM-запрос
`event_log_rows()` строит эквивалентную выборку. SQL ниже предназначен для BI,
аналитиков и фазы 2 (миграция/ETL).

```sql
CREATE VIEW v_events_maintenance AS
SELECT
    e.id AS event_id,
    e.task_id AS case_id,
    e.ts AS timestamp,
    e.activity AS activity_code,
    CASE e.activity
        WHEN 'created' THEN 'Создана'
        WHEN 'assigned' THEN 'Назначена'
        WHEN 'in_progress' THEN 'В работе'
        WHEN 'done' THEN 'Выполнена'
        WHEN 'closed' THEN 'Закрыта'
        WHEN 'cancelled' THEN 'Отменена'
        WHEN 'escalated_warn_to_crit' THEN 'Эскалация'
        WHEN 'auto_closed' THEN 'Автозакрыта'
        ELSE e.activity
    END AS activity_name,
    e.actor,
    e.details,
    t.equipment_id,
    t.parameter,
    eq.model AS equipment_model,
    eq.serial_no
FROM task_event AS e
JOIN maintenance_task AS t ON t.id = e.task_id
LEFT JOIN equipment AS eq ON eq.id = t.equipment_id;
```

### 5.3. Маппинг кодов статусов и активностей

| Код активности | Русская подпись UI | Статус задачи после события |
|---|---|---|
| `created` | Создана | `created` |
| `assigned` | Назначена | `assigned` |
| `in_progress` | В работе | `in_progress` |
| `done` | Выполнена | `done` |
| `closed` | Закрыта | `closed` |
| `cancelled` | Отменена | `cancelled` |
| `escalated_warn_to_crit` | Эскалация | статус не меняется, меняется `priority` |
| `auto_closed` | Автозакрыта | `closed` (`closed_reason=auto_ok`) |

---

## 6. DDL и примеры SQL

### 6.1. DDL для SQLite (как в MVP)

```sql
CREATE TABLE IF NOT EXISTS task_event (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    task_id INTEGER NOT NULL,
    ts DATETIME NOT NULL,
    activity VARCHAR(40) NOT NULL,
    actor VARCHAR(50) NOT NULL DEFAULT 'system',
    details TEXT,
    CONSTRAINT fk_task_event_task
        FOREIGN KEY (task_id) REFERENCES maintenance_task (id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS ix_task_event_task_ts
    ON task_event (task_id, ts);
```

### 6.2. Вариант для PostgreSQL (фаза 2)

```sql
CREATE TABLE task_event (
    id BIGSERIAL PRIMARY KEY,
    task_id BIGINT NOT NULL REFERENCES maintenance_task (id) ON DELETE CASCADE,
    ts TIMESTAMPTZ NOT NULL,
    activity VARCHAR(40) NOT NULL,
    actor VARCHAR(50) NOT NULL DEFAULT 'system',
    details TEXT
);

CREATE INDEX ix_task_event_task_ts ON task_event (task_id, ts);
```

Ограничения `CHECK (activity IN (...))` в MVP нет: допустимые коды контролируются
константами `app/models/event.py` и тестами. При переходе на PostgreSQL CHECK можно
добавить отдельным ADR.

### 6.3. Пример загрузки события приложением

```sql
INSERT INTO task_event (task_id, ts, activity, actor, details)
VALUES (:task_id, :ts_utc, :activity, :actor, :details);
```

В MVP запись выполняет `services/event_log.py` (`log_task_event`) в той же
транзакции, что и изменение задачи; коммит делает вызывающий код.

### 6.4. Идемпотентное дозаполнение (backfill / восстановление)

Пример для восстановления отсутствующих событий `created` по существующим задачам.
В штатном потоке MVP не используется — только для миграции или ремонта журнала.

```sql
INSERT INTO task_event (task_id, ts, activity, actor, details)
SELECT m.id, m.created_at, 'created', 'system', 'backfill'
FROM maintenance_task AS m
WHERE NOT EXISTS (
    SELECT 1
    FROM task_event AS e
    WHERE e.task_id = m.id
      AND e.activity = 'created'
);
```

Аналогично дозаполняется `auto_closed` для закрытых задач с `closed_reason = 'auto_ok'`
и `closed`/`cancelled` — по `closed_at` и `closed_reason`. Критерий идемпотентности —
наличие события `(task_id, activity)` с тем же временем.

### 6.5. Пример выборки event log для экспорта

```sql
SELECT
    e.task_id AS case_id,
    e.activity,
    e.ts AS timestamp,
    e.task_id,
    t.equipment_id,
    t.parameter
FROM task_event AS e
JOIN maintenance_task AS t ON t.id = e.task_id
ORDER BY e.ts, e.id;
```

Формат `timestamp` в CSV — UTC ISO-8601 с суффиксом `Z` (сериализация в
`app/schemas/common.iso_utc`), колонки — в порядке `case_id, activity, timestamp,
task_id, equipment_id, parameter`.

### 6.6. Пример выборки переходов (для аналитики)

```sql
WITH ordered AS (
    SELECT
        task_id,
        ts,
        activity,
        LAG(activity) OVER (PARTITION BY task_id ORDER BY ts, id) AS prev_activity
    FROM task_event
)
SELECT
    prev_activity AS activity_from,
    activity AS activity_to,
    COUNT(*) AS transitions
FROM ordered
WHERE prev_activity IS NOT NULL
GROUP BY prev_activity, activity
ORDER BY transitions DESC, activity_from, activity_to;
```

Медианные длительности переходов в MVP считаются в Python
(`process_analytics.process_map`), SQL-пример приведён для внешней аналитики.

---

## 7. Правила пересборки event log

| Ситуация | Правило | Реализация в MVP |
|---|---|---|
| Изменение задачи | Новое событие дописывается в момент изменения (append-only), пересборка не требуется | `monitoring` и `POST/PATCH /api/tasks` вызывают `log_task_event` в той же транзакции |
| Старт приложения | Event log не пересобирается; недостающие таблицы создаёт `create_all` | `lifespan` → `Base.metadata.create_all`; события сохраняются как есть |
| `init_db.py --reset` | Полное пересоздание схемы (`drop_all` + `create_all` + автосед), event log пуст до новых задач | ADR-017, `scripts/init_db.py --reset` |
| Сброс демо (`POST /api/demo/reset`, кнопка UI) | Задачи и их события очищаются каскадно/явным `DELETE`, затем пересев синтетики | `services/demo.py`; `task_event` удаляется вместе с задачами |
| Retention измерений | Удаление старых `measurement` не затрагивает event log задач | Retention работает только с `measurement` (ADR-020, ADR-021) |
| Пересборка по расписанию | В MVP отсутствует; в фазе 2 — идемпотентный ETL/пересборка по `task_event` + `maintenance_task` | Не реализовано; при внедрении — отдельное решение/ADR |
| Восстановление истории | Ручной идемпотентный `INSERT ... SELECT` из раздела 6.4 | Не автоматизировано; используется как процедура восстановления |

Правила не меняют контракт API. Любая фоновая пересборка в фазе 2 должна
сохранять `case_id = task_id`, UTC-время и коды активностей, а также не создавать
дублей событий. Ссылки: ADR-016 (event log), ADR-017 (`init_db --reset`),
ADR-021 (retention в `DEMO_MODE`), ADR-022 (эта спецификация).

---

## 8. Метрики и отчёты

### 8.1. Сводка process mining

| Метрика | Формула / правило | Поле `GET /api/process/summary` |
|---|---|---|
| MTTR | Медиана `closed_at - created_at` (в минутах) по задачам `status=closed` с непустым `closed_at`; `null`, если закрытых задач нет; округление до 0.1 | `mttr_minutes` |
| Доля автозакрытий | Число `closed`-задач с `closed_reason='auto_ok'`, делённое на число всех `closed`-задач; `0.0`, если закрытых нет; округление до 0.0001 | `auto_close_share` |
| Эскалации | Число записей `task_event` с `activity='escalated_warn_to_crit'` | `escalation_count` |
| Просроченные открытые | Число задач в статусах `created`, `assigned`, `in_progress`, `done`, созданных более чем `open_overdue_minutes` (60 мин) назад | `open_overdue` |
| Карта переходов | Последовательные пары `activity_from → activity_to` внутри кейса; для каждой пары — `count` и `median_minutes`; сортировка по `count` убыв., затем по кодам; топ-10 | `top_transitions` |

Пример ответа:

```json
{
  "mttr_minutes": 20.0,
  "auto_close_share": 0.5,
  "escalation_count": 2,
  "open_overdue": 1,
  "top_transitions": [
    {"activity_from": "created", "activity_to": "assigned", "count": 3, "median_minutes": 5.0}
  ]
}
```

### 8.2. Экспорт и отчёты

- `GET /api/process/summary` — JSON-сводка (раздел 8.1).
- `GET /api/process/export.csv` — CSV, `Content-Type: text/csv; charset=utf-8`,
  `Content-Disposition: attachment; filename="task_events.csv"`. Колонки:
  `case_id, activity, timestamp, task_id, equipment_id, parameter`; строки
  упорядочены по `ts`, `id`; значения `activity` — коды, не русские подписи.
- Карточка «Процесс ТО» на дашборде: `GET /dashboard/process` (HTMX-фрагмент,
  обновление каждые 30 с и по событию `tasks-changed`).
- График/карта переходов в MVP — таблица топ-10 переходов; полноценная карта
  процесса и варианты (variants) — фаза 2.
- **XES/pm4py** — фаза 2: экспорт XES, conformance checking, variants, bottleneck,
  rework, throughput, cycle time, lead time. В MVP не реализованы; CSV — основной
  формат обмена (ADR-016, ADR-022).

---

## 9. Связь с SPEC, API и DECISIONS

| Документ | Раздел | Связь |
|---|---|---|
| [docs/SPEC.md](SPEC.md) | §4.6 (FR-15), §4.7, §4.11 | Требования к process mining, модели `task_event` и отчётам |
| [docs/API.md](API.md) | «Process mining (Этап 8)» | Контракты `GET /api/process/summary`, `GET /api/process/export.csv`, `GET /dashboard/process` |
| [docs/DIAGRAMS.md](DIAGRAMS.md) | §8–§10 | ER event log, BPMN процесса ТО, sequence process mining |
| [docs/DECISIONS.md](DECISIONS.md) | ADR-016, ADR-017, ADR-021, ADR-022 | Event log, `init_db --reset`, retention, настоящая спецификация |
| [docs/INITIATIVE_CARD.md](INITIATIVE_CARD.md) | Этапы 8 и 8.1 | Место process mining в жизненном цикле инициативы IT.P.26-01 |
| [docs/PROJECT_PASSPORT.md](PROJECT_PASSPORT.md) | KPI и бюджет | Целевые метрики пилота; финансовая модель — вне MVP |
| [docs/TEST_SCENARIOS.md](TEST_SCENARIOS.md) | §1.7 (T-P1..T-P10) | Проверка метрик, CSV, карточки процесса и записи событий |
| [docs/internal/PROGRESS.md](internal/PROGRESS.md) | Этапы 8, 8.1, 8.2 | Фактическая реализация и проверки |