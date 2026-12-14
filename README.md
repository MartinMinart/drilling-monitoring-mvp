# Цифровая буровая — MVP

MVP веб-приложения для мониторинга насосного оборудования буровой установки:
цифровые паспорта, регламенты, автоматические задачи на обслуживание.

> Данные синтетические. Проект — учебно-портфолио кейс.

## Статус
Этап 0–1: скелет, документация, деплой-конфигурация.
Далее: модели и API (Этапы 2–4), дашборд и демо-режим (Этапы 5–6), упаковка (Этап 7).

## Стек
Python 3.12 · FastAPI · SQLAlchemy 2.0 · SQLite · Jinja2 · pytest · ruff

## Быстрый старт (локально)
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python scripts/init_db.py
uvicorn app.main:app --reload
```
Открыть: http://127.0.0.1:8000/health · /docs · /dashboard

## Быстрый старт (локально)

Требуется Python 3.12 (рекомендуется `py install 3.12`, если не установлен).

```powershell
# 1. Создать и активировать окружение (Python 3.12)
py -3.12 -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1

# 2. Установить зависимости
pip install -r requirements.txt

# 3. Создать БД и засеять синтетику
python scripts/init_db.py
#    Схема устарела (меняли модели)? Пересоздать БД с нуля:
python scripts/init_db.py --reset

# 4. Запустить сервер
uvicorn app.main:app --reload
Открыть в браузере: http://127.0.0.1:8000/health · /docs · /dashboard

Первый заход после сна Render ~50 секунд (free plan).

```
> Примечание: `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` нужен только один раз в новом окне PowerShell, чтобы разрешить запуск `Activate.ps1`. Если политика уже разрешена — строку можно опустить.
```
### 2.2. Для терминала — «правильный цикл проверки перед коммитом»

Выполняй в активированном `.venv` (в начале строки должно быть `(.venv)`):

```powershell
# 0. Убедиться, что окружение активно
.\.venv\Scripts\Activate.ps1

# 1. Линтер
ruff check .

# 2. Тесты
pytest -v

# 3. Инициализация БД (идемпотентно; после правок моделей — с --reset)
python scripts/init_db.py --reset

# 4. Локальный запуск (в отдельном окне или через Ctrl+C)
uvicorn app.main:app --reload
# Проверить в браузере: /health, /docs, /dashboard
# Если все 4 шага зелёные — коммит и push:
```
```powershell
git add .
git commit -m "Stage 2: models, DB, seed, docs updates"
git push
```

## Деплой
Render Blueprint (`render.yaml`). Первый заход после сна ~50 секунд (free plan).

## Живое демо
### (ссылка появится после деплоя; добавить сюда URL `https://<service>.onrender.com`)

## Адаптация под другую отрасль
Код универсален: `Equipment`, `Regulation`, `Measurement` не привязаны к нефтянке.
Тот же MVP подходит для металлургии (насосы оборотного водоснабжения, дымососы)
заменой `data/synthetic/*.json` и названий параметров — без изменения архитектуры.

## Документация
См. `docs/` и `AGENTS.md`.
