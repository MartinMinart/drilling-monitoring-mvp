# Цифровая буровая — MVP

MVP веб-приложения для мониторинга насосного оборудования буровой установки:
цифровые паспорта, регламенты, автоматические задачи на обслуживание.

> Данные синтетические. Проект — учебно-портфолио кейс.

## Статус
Этап 0: скелет + деплой. Далее — документация (Этап 1), модели и API (Этапы 2–4),
дашборд и демо-режим (Этапы 5–6).

## Стек
Python 3.12 · FastAPI · SQLAlchemy 2.0 · SQLite · Jinja2 · pytest · ruff

## Быстрый старт (локально)
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```
Открыть: http://127.0.0.1:8000/health · /docs · /dashboard

## Деплой
Render Blueprint (`render.yaml`). Первый заход после сна ~50 секунд (free plan).

## Документация
См. `docs/` (появится на Этапе 1) и `AGENTS.md`.
```

---


## Что ты делать после запуска скрипта

```powershell
cd drilling-monitoring-mvp
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
ruff check .
pytest -v
uvicorn app.main:app --reload
```

Ожидаемый результат:
- `ruff check .` — `All checks passed!`
- `pytest -v` — 3 passed.
- В браузере: `http://127.0.0.1:8000/health` → JSON со `"status": "ok"`; `/docs` → Swagger; `/dashboard` → заглушка с навигацией.
