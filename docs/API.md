# API — «Цифровая буровая»

**Base URL (локально):** `http://127.0.0.1:8000`
**Base URL (Render):** `https://<service>.onrender.com`
**Аутентификация:** `X-API-Key` для `POST/PATCH/demo`. `GET` открыты.
**Формат:** JSON. Ошибки: `{ "detail": "..." }`.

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
Список оборудования.
```json
[
  {"id":1,"model":"ЦНС-38","serial_no":"SN-001","type":"pump","rig_id":1,"status":"ok"}
]
```

### GET /api/equipment/{id}
Одно оборудование. `404`, если нет.

### GET /api/equipment/{id}/passport
Цифровой паспорт.
```json
{
  "inventory_no":"INV-001",
  "pdf_manual_url":"/static/manuals/pump_cns38.pdf",
  "history":[{"date":"2026-11-01","type":"Замена масла","comment":"ТО-1"}]
}
```

### GET /api/equipment/{id}/measurements?from=&to=&limit=
Измерения за период (UTC), сортировка по `measured_at`.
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
Ответ `201`:
```json
{"id":101,"equipment_id":1,"parameter":"pressure","value":55.0,"measured_at":"...","status":"crit"}
```
Ошибки: `401` (ключ), `404` (оборудование), `422` (параметр не из справочника).
Побочный эффект: `check_regulations` (создание/закрытие задачи).

---

## Задачи

### GET /api/tasks?status=Создана
Список задач (фильтр по статусу опционален).

### POST /api/tasks  🔑 X-API-Key
```json
{"equipment_id":1,"parameter":"vibration","type":"Проверить вибрацию"}
```

### PATCH /api/tasks/{id}  🔑 X-API-Key
```json
{"status":"В работе"}
```
Допустимые переходы: Создана → Назначена → В работе → Выполнена → Закрыта;
из «В работе» можно в «Отменена». Иначе `409`.

---

## Дашборд

### GET /api/dashboard/status
Светофор:
```json
[{"id":1,"model":"ЦНС-38","status":"crit","critical_params":["vibration"]}]
```

---

## Демо (только DEMO_MODE=true)  🔑 X-API-Key

### POST /api/demo/reset
Очищает `measurements` и `maintenance_task`, пересевает сценарий. `200`.

### POST /api/demo/accident
Пишет критическое измерение по первому насосу. `200`.

---

## Swagger
`GET /docs` — интерактивная документация (OpenAPI 3.1).
```

