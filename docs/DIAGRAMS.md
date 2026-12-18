# Диаграммы (Mermaid)

Все схемы — в формате Mermaid (рендерится в GitHub, VS Code, Obsidian).

---

## 1. BPMN (упрощённый) — процесс «Срабатывание предупреждения»

```mermaid
flowchart TD
    A(["Смена началась"]) --> B["Датчики снимают параметры"]
    B --> C{"Edge: параметр в норме?"}
    C -- да --> D["Агрегаты по VSAT в центр"]
    D --> E["Дашборд: зелёный"]
    C -- нет --> F["Edge формирует событие + агрегат"]
    F --> G["Сервер: проверка регламента"]
    G --> H["Автосоздание задачи на обслуживание"]
    H --> I["Резервная заявка на склад"]
    H --> J["Уведомление на планшет слесарю"]
    J --> K["Слесарь вносит факт ремонта"]
    K --> L{"Есть интернет?"}
    L -- да --> M["Данные на сервер сразу"]
    L -- нет --> N["Локальный кэш планшета"]
    N --> O["Синхронизация при связи"]
    M --> P["Задача закрыта, паспорт обновлён"]
    O --> P
    P --> Q["Дашборд обновлён"]
```

---

## 2. IDEF0 (функциональные блоки)

```mermaid
flowchart TB
    %% Входы (I), Управление (C), Выходы (O), Механизмы (M)
    I1[Сигналы датчиков] --> F1
    C1[Нормативы руководств] -.-> F1
    M1[Edge-устройство] -.-> F1

    F1["A1. Сбор и локальная обработка<br/>телеметрии"] --> O1[Агрегаты, события]

    O1 --> F2
    C2[Регламент передачи] -.-> F2
    M2[Канал VSAT] -.-> F2

    F2["A2. Передача данных в центр"] --> O2[Данные на сервере]

    O2 --> F3
    I3[Данные ПТО, PDF] --> F3
    C3[Структура паспорта] -.-> F3
    M3[Сервер, веб-клиент] -.-> F3

    F3["A3. Ведение цифровых паспортов"] --> O3[Актуальный паспорт]

    O3 --> F4
    C4[Предельные значения] -.-> F4
    M4[Дашборд, планшет] -.-> F4

    F4["A4. Мониторинг и триггер<br/>обслуживания"] --> O4[Статус, задача, уведомление]

    O4 --> F5
    C5[Чек-лист, права роли] -.-> F5
    M5[Планшет offline+sync] -.-> F5

    F5["A5. Внесение фактов<br/>обслуживания"] --> O5[Обновлённый паспорт]
```

---

## 3. UML — классы (упрощённо)

```mermaid
classDiagram
    class Equipment {
      +int id
      +str model
      +str serial_no
      +date install_date
      +str type
      +str role
      +int rig_id
    }
    class DigitalPassport {
      +int id
      +int equipment_id
      +str inventory_no
      +str pdf_manual_url
      +list history
      +add_maintenance(record)
      +get_history()
    }
    class Regulation {
      +int id
      +str equipment_type
      +str parameter
      +str unit
      +float warn_min
      +float warn_max
      +float crit_min
      +float crit_max
      +str action
      +int interval_hours
      +check(value) str
    }
    class Measurement {
      +int id
      +int equipment_id
      +str parameter
      +float value
      +datetime measured_at
    }
    class MaintenanceTask {
      +int id
      +int equipment_id
      +str parameter
      +str type
      +str status
      +datetime created_at
      +datetime closed_at
      +assign(user)
      +close(fact)
    }
    Equipment "1" -- "1" DigitalPassport
    Equipment "1" -- "*" Measurement
    Equipment "1" -- "*" MaintenanceTask
    Regulation "*" -- "1" Equipment : по типу
```

---

## 4. ER — таблицы и связи

```mermaid
erDiagram
    EQUIPMENT ||--|| PASSPORT : has
    EQUIPMENT ||--o{ MEASUREMENT : has
    EQUIPMENT ||--o{ MAINTENANCE_TASK : has
    EQUIPMENT {
      int id PK
      string model
      string serial_no
      date install_date
      string type
      string role
      int rig_id
    }
    PASSPORT {
      int id PK
      int equipment_id FK
      string inventory_no
      string pdf_manual_url
    }
    REGULATION {
      int id PK
      string equipment_type
      string parameter
      string unit
      float warn_min
      float warn_max
      float crit_min
      float crit_max
      string action
      int interval_hours
    }
    MEASUREMENT {
      int id PK
      int equipment_id FK
      string parameter
      float value
      datetime measured_at
    }
    MAINTENANCE_TASK {
      int id PK
      int equipment_id FK
      string parameter
      string type
      string status
      datetime created_at
      datetime closed_at
    }
```

---

## 5. Sequence — «Срабатывание предупреждения»

```mermaid
sequenceDiagram
    participant D as Датчик
    participant E as Edge
    participant S as Сервер
    participant T as Планшет
    participant W as Склад
    D->>E: параметр
    E->>E: сравнение с регламентом
    E->>S: событие + агрегат
    S->>S: проверка регламента
    S->>S: создать задачу
    S->>W: резервная заявка
    S->>T: уведомление + инструкция
    T-->>S: подтверждение
    T->>S: факт ремонта (или кэш)
    S->>S: обновить паспорт, закрыть задачу
```

---

## 6. Sequence — «Внесение данных без интернета»

```mermaid
sequenceDiagram
    participant U as Слесарь
    participant P as Планшет
    participant C as Локальный кэш
    participant S as Сервер
    U->>P: внести факт ремонта
    P->>P: проверка связи (нет)
    P->>C: сохранить в очередь
    P-->>U: «сохранено локально»
    Note over P,C: ... время ...
    P->>P: связь восстановлена
    P->>C: взять очередь
    P->>S: отправить очередь
    S-->>P: подтверждение
    P->>C: очистить очередь
```

---

## 7. State — жизненный цикл задачи

```mermaid
stateDiagram-v2
    state "Создана" as Created
    state "Назначена" as Assigned
    state "В работе" as InProgress
    state "Выполнена" as Done
    state "Закрыта" as Closed
    state "Отменена" as Cancelled

    [*] --> Created
    Created --> Assigned: назначить исполнителя
    Assigned --> InProgress: взять в работу
    InProgress --> Done: работа завершена
    InProgress --> Cancelled: ошибочно создана
    Done --> Closed: проверка и подтверждение
    Closed --> [*]
    Cancelled --> [*]
```

---

## 8. ER — event log задач (`task_event` / `v_events_maintenance`)

```mermaid
erDiagram
    EQUIPMENT ||--o{ MAINTENANCE_TASK : has
    MAINTENANCE_TASK ||--o{ TASK_EVENT : writes
    MAINTENANCE_TASK ||--o{ V_EVENTS_MAINTENANCE : view

    EQUIPMENT {
      int id PK
      string model
      string serial_no
    }
    MAINTENANCE_TASK {
      int id PK
      int equipment_id FK
      string parameter
      string status
      string priority
      datetime created_at
      datetime closed_at
      string closed_reason
    }
    TASK_EVENT {
      int id PK
      int task_id FK
      datetime ts
      string activity
      string actor
      string details
    }
    V_EVENTS_MAINTENANCE {
      int event_id
      int case_id
      datetime timestamp
      string activity_code
      string activity_name
      int equipment_id
      string parameter
    }
```

`V_EVENTS_MAINTENANCE` — логическое SQL-представление (VIEW) над `task_event` и
`maintenance_task` с русскими подписями активностей; в MVP создаётся при необходимости
для BI, в коде используется эквивалентный ORM-запрос. `case_id = task_id`.
Индекс `ix_task_event_task_ts (task_id, ts)` ускоряет историю кейса.

---

## 9. BPMN (упрощённо) — процесс ТО и переходы задачи

```mermaid
flowchart TD
    START(["Триггер мониторинга:<br/>crit_measurement / warn"]) --> CHECK{"Регламент найден?"}
    CHECK -- нет --> UNKNOWN["Статус unknown<br/>задача не создаётся"]
    CHECK -- да --> DUP{"Открытая задача по<br/>equipment_id + parameter есть?"}
    DUP -->|нет, warn| CREATED_W["Создать задачу planned<br/>событие created"]
    DUP -->|нет, crit| CREATED_C["Создать задачу urgent<br/>событие created"]
    DUP -->|да, crit| ESC{"Приоритет уже urgent?"}
    ESC -->|нет| ESCALATED["priority planned → urgent<br/>событие escalated_warn_to_crit"]
    ESC -->|да| KEEP["Задачу не дублировать"]
    DUP -->|да, K подряд ok| AUTO["Автозакрытие<br/>closed + auto_closed<br/>closed_reason=auto_ok"]
    CREATED_W --> ASSIGNED["assigned<br/>Назначена"]
    CREATED_C --> ASSIGNED
    ASSIGNED --> IN_PROGRESS["in_progress<br/>В работе"]
    IN_PROGRESS --> DONE["done<br/>Выполнена"]
    IN_PROGRESS --> CANCELLED["cancelled<br/>Отменена"]
    DONE --> CLOSED["closed<br/>Закрыта"]
    AUTO --> CLOSED
    CLOSED --> END(["Кейс завершён"])
    CANCELLED --> END
    UNKNOWN --> END
```

Упрощение: ветка `warn` по уже открытой задаче не создаёт событие; `cancelled` также
выполняется системой при закрытии осиротевшей задачи после рестарта
(`closed_reason=stale_restart`). Автозакрытие и рестарт-отмена обходят пользовательский
автомат статусов и пишут события `auto_closed` / `cancelled`.

---

## 10. Sequence — process mining: event log → метрики → CSV/дашборд

```mermaid
sequenceDiagram
    participant M as monitoring / API задач
    participant DB as task_event (event log)
    participant A as process_analytics
    participant API as /api/process/*
    participant UI as Дашборд «Процесс ТО»
    participant CSV as Аналитик / CSV
    participant PY as XES/pm4py (фаза 2)

    M->>DB: INSERT event (created, assigned, ..., auto_closed)
    Note over M,DB: append-only в транзакции изменения задачи
    API->>A: GET /api/process/summary
    A->>DB: SELECT task_event JOIN maintenance_task
    A->>A: MTTR, auto_close_share, escalation_count, open_overdue, top_transitions
    A-->>API: JSON-сводка
    API-->>UI: GET /dashboard/process (HTMX, 30 с / tasks-changed)
    API->>A: GET /api/process/export.csv
    A->>DB: SELECT event log JOIN maintenance_task
    A-->>CSV: CSV (case_id, activity, timestamp, task_id, equipment_id, parameter)
    CSV -.-> PY: XES и conformance checking — фаза 2
```