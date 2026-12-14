
# API — «Цифровая буровая»

- **Base URL (локально):** `http://127.0.0.1:8000`
- **Base URL (Render):** `https://<service>.onrender.com`
- **Аутентификация:** `X-API-Key` для `POST/PATCH/api-demo`. `GET` открыты.
- **Формат:** JSON. Ошибки: `{ "detail": "..." }`.

---

## Система

### GET /health
Проверка живости. Используется Render healthCheck.
```json
{"status":"ok","app":"Drilling Monitoring MVP","version":"0.1.0","env":"production","demo_mode":true}
```

---

## Оборудование

### GET /api/equipment
Список оборудования (статус — худший из последних значений параметров).
```json
[
  {"id":1,"model":"УНБТ-950","serial_no":"SN-001","type":"pump","rig_id":1,"status":"ok"}
]
```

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
Измерения за период (UTC), сортировка по `measured_at`, `limit` default 60, max 500.
Если `from > to` → `422`.
В Python параметр `from` принимается через `Query(alias="from")`, переменная `start`.
```json
[{"parameter":"pressure","value":42.5,"measured_at":"2026-12-10T09:00:00Z"}]
```

---

## Измерения

### POST /api/measurements  🔑 X-API-Key
Тело:
```json
{"equipment_id":1,"parameter":"pressure","value":55.0}
```
`measured_at` опционален (UTC); значения из будущего → `422`.
Ответ `201`:
```json
{"id":101,"equipment_id":1,"parameter":"pressure","value":55.0,"measured_at":"...","status":"crit"}
```
Ошибки: `401` (ключ), `404` (оборудование), `422` (параметр не из справочника / будущее время).
Побочный эффект: `check_regulations` (создание/эскалация/автозакрытие задачи).

---

## Задачи

### GET /api/tasks?status=
Список задач. Статусы — коды: `created`, `assigned`, `in_progress`, `done`, `closed`, `cancelled`.
В UI подписи русские (маппинг в `app/web/`).

### POST /api/tasks  🔑 X-API-Key
```json
{"equipment_id":1,"parameter":"vibration","type":"Проверить вибрацию","priority":"planned"}
```

### PATCH /api/tasks/{id}  🔑 X-API-Key
```json
{"status":"in_progress"}
```
Допустимые переходы: `created → assigned → in_progress → done → closed`; из `in_progress`
можно в `cancelled`. Автозакрытие (`* → closed`, `closed_reason="auto_ok"`) выполняется
сервисом мониторинга, а не пользователем. Невалидный переход → `409`.

---

## Дашборд

### GET /api/dashboard/status
Светофор: `ok / warn / crit / unknown`. Сортировка: `crit → warn → unknown → ok`,
затем по `id`.
```json
[{"id":1,"model":"УНБТ-950","status":"crit","critical_params":["vibration"]}]
```

---

## Демо (только DEMO_MODE=true)

### POST /api/demo/reset  🔑 X-API-Key
Очищает `measurements`, `maintenance_task`, `maintenance_history`, пересевает. `200`.

### POST /api/demo/accident  🔑 X-API-Key
Пишет `crit`-измерение по первому насосу. `200`.

---

## UI-маршруты (без ключа, HTMX)

### POST /dashboard/demo/accident
Кнопка «Смоделировать аварию» на дашборде. Без `X-API-Key`; пишет crit-измерение,
прогоняет мониторинг и возвращает HTMX-фрагмент таблицы + `HX-Trigger: tasks-changed`.
Глобальный cooldown 10 с; при повторном нажатии раньше — `429` и сообщение
«подождите» в блоке `#demo-status`. При `DEMO_MODE=false` → `404`.

### POST /dashboard/demo/reset
Кнопка «Сбросить демо»: очищает измерения, задачи и историю ТО, пересевает синтетику
и возвращает HTMX-фрагмент таблицы. Без ключа, только при `DEMO_MODE=true`,
глобальный cooldown 10 с (`429`).

### GET /dashboard/table
HTML-фрагмент таблицы оборудования для HTMX-автообновления (каждые 5 с).

### GET /dashboard/tasks
HTML-фрагмент активных задач (`created`/`assigned`/`in_progress`); обновляется
каждые 10 с и по событию `tasks-changed` после демо-действий.

### GET /equipment/{id}
HTML-карточка оборудования: паспорт, история ТО, график тренда (Chart.js, последние
60 измерений по параметру, линии порогов). Неизвестный `id` → `404`.

---

## Swagger
`GET /docs` — интерактивная документация (OpenAPI 3.1).
