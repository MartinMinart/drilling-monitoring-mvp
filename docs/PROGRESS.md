# PROGRESS — лог этапов

## Этап 0. Skeleton + готовность к Render — 2026-12-14
- Создана структура `drilling-monitoring-mvp`.
- Настроен Python 3.12.10 (`py install 3.12`), venv, зависимости.
- Добавлены `app/main.py`, `config.py`, шаблоны, стили, тесты, Dockerfile, render.yaml, CI.
- Проверки: `ruff check .` — All checks passed; `pytest -v` — 3 passed;
  `GET /health` → 200 OK.
- Примечание: добавлен `<link rel="icon" href="data:,">` — убран 404 на favicon.

## Этап 1. Документация — 2026-12-14
- Созданы 15 документов в `docs/` (включая `CODE_TOUR`, `CHEATSHEET_THEORY`, `GLOSSARY`).
- Учтены правки ревью: коды статусов задач, 4 порога (min nullable), дедупликация +
  эскалация + автозакрытие + гистерезис, `unknown`, retention, `Query(alias="from")`,
  UI-маршруты демо без ключа, лимиты Render free, насосы НБТ/УНБТ.
- Исправлены Mermaid-диаграммы (IDEF0 без циклов, State с латинскими ID).
- Добавлен `.markdownlint.json` (отключены косметические правила MD022/031/032/040/047/060).

## Этап 2. Модели + БД + автосед — 2026-12-14
- Модели приведены к SPEC 0.3: `rig`, `equipment` (+ `site`, FK на `rig`),
  `passport` (1:1), `maintenance_history`, `regulation` (min-пороги nullable),
  `measurement` (+ индекс `ix_measurement_eq_time`), `maintenance_task`
  (`priority`, `comment`, `closed_reason`; статусы — коды `created`..`cancelled`).
- `app/models/common.py` — общий `utcnow()`; `created_at`/`measured_at` — tz-aware UTC.
- Синтетика: `rig.json`, `equipment.json` (+ `site`), `maintenance_history.json`,
  `regulations.json` (`motor_hours`: только max, `warn_min`/`crit_min` = null).
- `seed.py`: идемпотентный сев (буровая → оборудование → паспорта → история → регламенты),
  понятная `FileNotFoundError` при отсутствии файла синтетики.
- `scripts/init_db.py`: убран `import *`, E402 закрыт `# noqa`; работает и как
  `python scripts/init_db.py`, и как `python -m scripts.init_db`.
- `tests/conftest.py`: `db_engine` (in-memory SQLite + `StaticPool`), `db_session`,
  `seed_minimal`, `client` (`dependency_overrides[get_db]`, без запуска `lifespan`).
- Тесты: `test_models.py` T-M1..T-M5 + `test_seed.py` (3 теста).
- Проверки: `ruff check .` — All checks passed; `pytest -v` — 11 passed;
  `python scripts/init_db.py` → `DB initialized and seeded.` (свежая БД:
  rig=1, equipment=4, passport=4, history=3, regulation=4);
  `uvicorn` → `/health`, `/docs`, `/dashboard` = 200.
- Известное: локальный `data/demo.db` создан до появления `equipment.site`
  (`create_all` не меняет существующие таблицы) — удалить и пересеять при следующем старте.
## Этап 3. API + тесты — [план]
## Этап 4. Мониторинг — [план]
## Этап 5. Дашборд — [план]
## Этап 6. Демо-режим — [план]
## Этап 7. Упаковка — [план]