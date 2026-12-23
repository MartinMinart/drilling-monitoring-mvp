
# API — «Цифровая буровая»

- **Base URL (локально):** `http://127.0.0.1:8000`
- **Base URL (Render):** `https://<service>.onrender.com`
- **Аутентификация:** `X-API-Key` для `POST/PATCH/api-demo`. `GET` открыты.
- **Формат:** JSON. Ошибки: `{ "detail": "..." }`.

---

## Система

### GET /health
Проверка живости. Используется Render healthCheck. Поле `background` показывает
статусы фоновых задач (`running` / `stopped`); при `DEMO_MODE=false` симулятор
остаётся `stopped`.
```json
{"status":"ok","app":"Drilling Monitoring MVP","version":"0.1.0","env":"production","demo_mode":true,"background":{"retention":"running","simulator":"running"}}
```

---

## Оборудование

### GET /api/equipment?limit=&offset=
Список оборудования (статус — худший из последних значений параметров).
Пагинация: `limit` default 100 (max 500), `offset` default 0; формат ответа не меняется.
```json
[
  {"id":1,"model":"УНБТ-950L","serial_no":"SN-001","install_date":"2024-05-01",
   "type":"mud_pump","role":"main","rig_id":1,"site":"БУ Северная-7","status":"ok"}
]
```
Поля `type` (`mud_pump` / `charge_pump` / `aux_pump`) и `role` (`main` / `charge` /
`aux`, nullable) добавлены в `EquipmentOut` аддитивно.

### GET /api/equipment/{id}
Одно оборудование. `404`, если нет.

### GET /api/equipment/{id}/passport
Цифровой паспорт с историей ТО.
```json
{
  "inventory_no":"INV-001",
  "pdf_manual_url":"/static/manuals/pump_unbt950.pdf",
  "history":[{"date":"2026-11-01","type":"Замена масла","comment":"ТО-1"}]
}
```

### GET /api/equipment/{id}/measurements?from=&to=&limit=
Измерения за период (UTC), сортировка по `measured_at`, `limit` default 60, max 1500.
Если `from > to` → `422`.
В Python параметр `from` принимается через `Query(alias="from")`, переменная `start`.
```json
[{"parameter":"pressure_discharge","value":24.5,"measured_at":"2026-12-10T09:00:00Z"}]
```

---

## Измерения

### POST /api/measurements  🔑 X-API-Key
Тело:
```json
{"equipment_id":1,"parameter":"pressure_discharge","value":29.5}
```
`measured_at` опционален (UTC); значения из будущего → `422`.
Ответ `201`:
```json
{"id":101,"equipment_id":1,"parameter":"pressure_discharge","value":29.5,"measured_at":"...","status":"crit"}
```
Ошибки: `401` (ключ), `404` (оборудование), `422` (параметр не из справочника / будущее время),
`503` (БД занята дольше ретраев — повторите запрос).
Побочный эффект: `check_regulations` (создание/эскалация/автозакрытие задачи).

---

## Задачи

### GET /api/tasks?status=&limit=&offset=
Список задач. Статусы — коды: `created`, `assigned`, `in_progress`, `done`, `closed`, `cancelled`.
В UI подписи русские (маппинг в `app/web/`). Пагинация: `limit` default 100 (max 500),
`offset` default 0.

### POST /api/tasks  🔑 X-API-Key
```json
{"equipment_id":1,"parameter":"vibration","type":"Проверить вибрацию","priority":"planned"}
```
Создаёт задачу в статусе `created`. Неизвестное оборудование → `404`. Если по паре
`(equipment_id, parameter)` уже есть открытая задача (`created`, `assigned`,
`in_progress`, `done`) → `409` (`Open task already exists...`): дубль запрещён
частичным уникальным индексом БД `ux_task_open_eq_param`; гонка (`IntegrityError`)
также возвращает `409`. После закрытия/отмены задачи новую открытую на ту же пару
создать можно.

### PATCH /api/tasks/{id}  🔑 X-API-Key
```json
{"status":"in_progress"}
```
Допустимые переходы: `created → assigned → in_progress → done → closed`; из `in_progress`
можно в `cancelled`. Автозакрытие (`* → closed`, `closed_reason="auto_ok"`) выполняется
сервисом мониторинга, а не пользователем. Невалидный переход → `409`.
POST/PATCH задач пишут события в `task_event` (actor=`api`, activity — код статуса или
`escalated_warn_to_crit`). Автоматические события пишет monitoring (`system`):
`created`, `escalated_warn_to_crit`, `auto_closed`, `cancelled`.

---

## Дашборд

### GET /api/dashboard/status
Светофор: `ok / warn / crit / unknown`. Сортировка: `crit → warn → unknown → ok`,
затем по `id`.
```json
[{"id":1,"model":"УНБТ-950L","status":"crit","critical_params":["vibration"]}]
```

---

## Process mining (Этап 8)

Модель event log, DDL, представление `v_events_maintenance`, правила пересборки и
формулы метрик — в [docs/PROCESS_MINING_SPEC.md](PROCESS_MINING_SPEC.md);
архитектурные решения — ADR-016 и ADR-022.

### GET /api/process/summary
Сводка по журналу событий задач. `GET` открыт.
```json
{
  "mttr_minutes": 20.0,
  "auto_close_share": 0.5,
  "escalation_count": 2,
  "open_overdue": 1,
  "top_transitions": [
    {"activity_from":"created","activity_to":"assigned","count":3,"median_minutes":5.0}
  ]
}
```
- `mttr_minutes` — медиана `closed_at - created_at` по `closed`-задачам (`null`, если закрытых нет).
- `auto_close_share` — доля `closed` с `closed_reason="auto_ok"` (0..1).
- `escalation_count` — число событий `escalated_warn_to_crit`.
- `open_overdue` — число открытых задач старше 60 минут.
- `top_transitions` — топ-10 переходов «activity_from → activity_to» с `count` и
  `median_minutes`.

### GET /api/process/export.csv
Выгрузка event log в CSV (`Content-Type: text/csv`, `Content-Disposition: attachment`).
Колонки: `case_id,activity,timestamp,task_id,equipment_id,parameter`;
`case_id = task_id`, `timestamp` — UTC ISO-8601 (`Z`). XES/pm4py — фаза 2 (ADR-016, ADR-022).

---

## Демо (только DEMO_MODE=true)

### POST /api/demo/reset  🔑 X-API-Key
Очищает `measurement`, `status_event`, `task_event`, `maintenance_task`, `maintenance_history`,
сбрасывает состояние симулятора и восстанавливает справочники, историю ТО и
сценарий измерений из синтетики (`seed_if_empty` + `seed_history_if_empty` +
`seed_measurements_if_empty`). После сброса последние точки сценария в норме:
все единицы — `ok`, активных задач нет.
Ответ `200`: `{"status":"ok"}`. Cooldown у API-маршрута отсутствует.
При `DEMO_MODE=false` → `404`.

### POST /api/demo/accident  🔑 X-API-Key
Пишет `crit`-измерение по первой единице оборудования (параметр `pressure_discharge`,
иначе `pressure`, иначе первый регламент её типа) и сразу прогоняет мониторинг
(создаёт/эскалирует задачу). Ответ `200`: `{"status":"ok"}`.
При `DEMO_MODE=false` → `404`.

---

## UI-маршруты (без ключа, HTMX)

UI POST-маршруты `/dashboard/demo/*` проверяют `Origin` (а при его отсутствии —
`Referer`): если источник не совпадает с `Host` запроса, возвращается `403` до
списания cooldown и без изменения данных. Запросы без обоих заголовков
допускаются.

### POST /dashboard/demo/step
Кнопка «Следующий шаг» на дашборде. Выполняет один шаг симулятора
(`run_simulator_step`: 0–2 случайных crit-параметра, обрыв связи по расписанию;
первый шаг после сброса — все `ok`) и возвращает HTMX-фрагмент таблицы +
`HX-Trigger: tasks-changed`. Без `X-API-Key`; глобальный cooldown 10 с (`429` и
сообщение «подождите» в `#demo-status`); при `DEMO_MODE=false` → `404`.

### POST /dashboard/demo/accident
Кнопка «Смоделировать аварию» на дашборде. Без `X-API-Key`; пишет crit-измерение,
прогоняет мониторинг и возвращает HTMX-фрагмент таблицы + `HX-Trigger: tasks-changed`.
Глобальный cooldown 10 с; при повторном нажатии раньше — `429` и сообщение
«подождите» в блоке `#demo-status`. При `DEMO_MODE=false` → `404`.

### POST /dashboard/demo/reset
Кнопка «Сбросить демо»: очищает измерения, события статусов (`status_event`), задачи
(`maintenance_task`, `task_event`)
и историю ТО, восстанавливает справочники, историю ТО и сценарий измерений из
синтетики (`seed_measurements_if_empty`); после сброса все статусы — `ok`,
активных задач нет. Возвращает HTMX-фрагмент таблицы + `HX-Trigger: tasks-changed`.
Без ключа, только при `DEMO_MODE=true`, глобальный cooldown 10 с (`429`).

### GET /dashboard/table
HTML-фрагмент таблицы оборудования для HTMX-автообновления (каждые 5 с).

### GET /dashboard/tasks
HTML-фрагмент активных задач (`created`/`assigned`/`in_progress`); обновляется
каждые 10 с и по событию `tasks-changed` после демо-действий.

### GET /dashboard/events
HTML-фрагмент журнала событий (последние 10: задачи и критические измерения);
обновляется каждые 10 с и по событию `tasks-changed`.

### GET /dashboard/process
HTML-фрагмент карточки «Процесс ТО» (MTTR, % автозакрытий, эскалации, просроченные,
топ-переходы); обновляется каждые 30 с и по событию `tasks-changed`.

### GET /equipment/{id}
HTML-карточка оборудования: паспорт, тип/роль, история ТО, график тренда (Chart.js).
Параметр выбирается в UI, период — `?period=day|week|month` (24 ч / 7 дней / 30 дней).
Подсказка о порогах включает зависимость давления нагнетания от диаметра поршня.
Ось X: `HH:MM` для дня и `DD.MM` для месяца; время UTC, пунктир — пороги warn/crit.
Без измерений за период — «Нет измерений за период». Неизвестный `id` → `404`.

Для буровых насосов УНБТ-950L/L2 (7 диаметров: 190→130 мм) и УНБТ-1180L1/L2
(6 диаметров: 190→140 мм) карточка выводит блок «Диаметр поршня и давление»:
селектор `#piston-diameter-select` (по умолчанию 150 мм), сводку
`#piston-limit-pressure` («Предельное давление насоса, МПа») и `#piston-kp-pressure`
(«Давление настройки КП 50-400, МПа») и таблицу всех диаметров; значения берутся из
`data/synthetic/pump_piston_table.json` (табл. 1 руководств по эксплуатации, см. `docs/SOURCES.md`),
сводка обновляется JS без перезагрузки. Query-параметра диаметра нет — выбор
происходит в UI. Пороги графика от диаметра не зависят. Для `charge_pump`
(Derrick Premium 250) и `aux_pump` (ШН-150) блок содержит «не применимо»; селектор
не выводится. Публичные JSON-контракты API не менялись.

### GET /equipment/{id}/manual
PDF-руководство из `digital_passport.pdf_manual_url`. Ответ — `application/pdf`
с `Content-Disposition: attachment`. Если файла нет или паспорт не заведён → `404`.

---

### GET /
Главная страница на всю ширину контейнера (1400 px; 1500 px на широких экранах):
описание пилота, состав насосного блока (2× УНБТ-950L, 2× Derrick Premium 250,
1× ШН-150), расширенный абзац о возможностях (телеметрия/измерения, графики и статусы,
уведомления и задачи, история измерений и обслуживания, техническая документация, журнал
обслуживания и акты с выгрузкой), «Что посмотреть», кнопки «Перейти на дашборд»,
«Документация API», «Проверка /health» и блок «Как читать статусы»: `ok` (в пределах
нормы), `warn` (вышел за warn-порог и не достиг crit; плановая задача), `crit` (за
crit-порогом; срочная задача), `unknown` (нет свежих данных / stale; в демо — обрыв
связи); `warn_max`/`crit_max` — верхняя граница, `warn_min`/`crit_min` — нижняя,
нижние пороги nullable для счётчиков (`motor_hours`); цветом выделяется только
отклонение, норма — приглушённый серый.

### Статика
`/static/style.css`, `/static/favicon.svg`, `/static/og-image.png` (PNG 1200×630,
светлая тема, 1–2 `crit` и остальные `ok`, без `unknown`/«Нет данных»),
`/static/manuals/*.pdf` (PDF-руководства УНБТ-950L, Derrick Premium 250, ШН-150).
В `base.html` подключены favicon, `meta description`, Open Graph и Twitter card
(`summary_large_image`); `og:description`/`twitter:description` не содержат «Нет данных».

---

## Swagger
`GET /docs` — интерактивная документация (OpenAPI 3.1).
