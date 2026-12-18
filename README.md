# Цифровая буровая — MVP

[![CI](https://github.com/MartinMinart/drilling-monitoring-mvp/actions/workflows/ci.yml/badge.svg)](https://github.com/MartinMinart/drilling-monitoring-mvp/actions/workflows/ci.yml)

**Пилот мониторинга насосного блока буровой:** BRD/Карточка инициативы → ФТТ → API → тесты → process mining. Синтетические данные.

MVP веб-приложения для мониторинга насосного оборудования буровой установки:
2 буровых насоса УНБТ-950L, 2 питающих Derrick Premium 250 (ГШН DE 250) и
1 вспомогательный ШН-150. Цифровые паспорта, 13 параметров и 24 регламента,
автоматические задачи на обслуживание, журнал событий и аналитика процесса ТО.

> Данные синтетические. Проект — учебно-портфолио кейс, NDA-материалов не содержит.

## Живое демо

- Дашборд: <https://drilling-monitoring-mvp.onrender.com/dashboard>
- Swagger: <https://drilling-monitoring-mvp.onrender.com/docs>
- Health: <https://drilling-monitoring-mvp.onrender.com/health>

> Render free plan: первый заход после сна занимает **~50 секунд** (cold start).
> Включён `DEMO_MODE=true`: симулятор пишет измерения каждые 8 секунд, а данные
> при рестарте пересоздаются из `data/synthetic/`.

## Скриншоты

| Светлая тема | Тёмная тема |
|---|---|
| ![Дашборд, светлая тема](docs/assets/dashboard-light.png) | ![Дашборд, тёмная тема](docs/assets/dashboard-dark.png) |

GIF-запись демо (по желанию): запустите `uvicorn app.main:app --reload`, откройте
`/dashboard` и запишите 10–15 секунд через OBS Studio или Bandicam (окно браузера,
10 fps, без звука), затем положите файл в `docs/assets/dashboard-demo.gif`.

## Возможности

- REST API оборудования, измерений и задач; `X-API-Key` для изменяющих запросов.
- Насосный блок из 5 единиц (2 буровых + 2 питающих + 1 вспомогательный),
  13 кодов параметров и 24 регламента (13 / 6 / 5 по типам насосов).
- Мониторинг по четырём порогам: `ok / warn / crit / unknown`.
- Дедупликация задач, эскалация `warn → crit`, автозакрытие после K подряд `ok`.
- Дашборд на HTMX + Chart.js: светофор, тип/роль единицы, активные задачи,
  журнал событий, тренды с выбором параметра и подсказкой о порогах.
- Process mining: MTTR, доля автозакрытий, эскалации, просроченные задачи,
  карта переходов и CSV-экспорт event log.
- Демо-режим: симулятор динамики, кнопки «Авария» и «Сброс».
- Светлая и тёмная темы, адаптивная верстка.

## Стек

Python 3.12 · FastAPI 0.115 · SQLAlchemy 2.0 · SQLite · Pydantic v2 ·
Jinja2 + HTMX · Chart.js · pytest · coverage · ruff · GitHub Actions.

## Архитектура

```mermaid
flowchart LR
    Browser["Браузер<br/>HTMX + Chart.js"] -->|HTTP/JSON<br/>HTMX-фрагменты| FastAPI["FastAPI<br/>app/api + app/web"]
    FastAPI --> Services["Сервисы<br/>monitoring · simulator<br/>retention · process_analytics"]
    Services --> DB[("SQLite<br/>data/demo.db")]
    Simulator["DEMO_MODE<br/>фоновый симулятор"] --> Services
    Edge["Edge / VSAT<br/>фаза 2"] -.->|телеметрия| FastAPI
```

MVP реализует центральный контур: приём измерений, мониторинг, задачи, дашборд.
Edge-агрегаты, VSAT-транспорт и offline-синхронизация планшета — фаза 2
(см. [ADR-012](docs/DECISIONS.md)).

## Быстрый старт (локально)

Требуется Python 3.12.

```powershell
py -3.12 -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python scripts/init_db.py --reset
uvicorn app.main:app --reload
```

Открыть: <http://127.0.0.1:8000/health> · <http://127.0.0.1:8000/docs> ·
<http://127.0.0.1:8000/dashboard>.

Запуск в Docker:

```powershell
docker compose up --build
```

Схема и синтетика создаются автоматически при старте, если БД пуста.

## Проверки перед коммитом

```powershell
ruff check .
pytest -v --cov=app --cov-report=term-missing
python scripts/init_db.py --reset
```

CI (GitHub Actions) выполняет те же шаги: install → ruff → pytest + coverage →
`init_db --reset`. Порог покрытия — 75 % (фактически ~94 %).

## Принятые решения

- [ADR-001](docs/DECISIONS.md): SQLite в MVP, PostgreSQL — для пилота.
- [ADR-003](docs/DECISIONS.md): фоновый симулятор внутри приложения при `DEMO_MODE`.
- [ADR-004](docs/DECISIONS.md): простой `X-API-Key` только для изменяющих запросов.
- [ADR-007](docs/DECISIONS.md): дедупликация, эскалация, автозакрытие и гистерезис.
- [ADR-016](docs/DECISIONS.md): event log `task_event`; CSV в MVP, XES/pm4py — фаза 2.
- [ADR-017](docs/DECISIONS.md): `create_all` + `init_db --reset` в MVP, Alembic — фаза 2.
- [ADR-018](docs/DECISIONS.md): GET открыты by design; rate limiting — фаза 2.
- [ADR-022](docs/DECISIONS.md): process mining spec, `task_events` / `v_events_maintenance`, правила пересборки; CSV в MVP, XES — фаза 2.
- [ADR-023](docs/DECISIONS.md): обезличенный паспорт проекта (IT-P-01); финансовая модель — вне MVP.
- [ADR-024](docs/DECISIONS.md): Data Governance в MVP — документы, роли, data contract и словарь; каталог данных и автоматизация — фаза 2.
- [ADR-025](docs/DECISIONS.md): ROI-модель гипотетическая с оговоркой; финансовая ФЭМ (IRR/NPV) — вне MVP.
- [ADR-026](docs/DECISIONS.md): состав блока — 2 буровых + 2 питающих + 1 вспомогательный;
  13 кодов параметров, 24 регламента, документы в `docs/equipment/`.

## Что дальше (фаза 2)

- Edge-сбор телеметрии и передача по VSAT; offline-синхронизация планшета.
- PostgreSQL и Alembic для эволюции схемы без пересоздания БД.
- SSO, роли, аудит действий и rate limiting.
- Process mining: XES/pm4py, conformance checking, variants и пересборка event log по
  расписанию, интеграция с учётной системой ТОиР — фаза 2
  (текущая модель и метрики: [docs/PROCESS_MINING_SPEC.md](docs/PROCESS_MINING_SPEC.md)).
- Бизнес-кейс и ФЭМ: CAPEX/OPEX, ТЭП, IRR/NPV, ЗОС — вне MVP
  (структура и KPI пилота: [docs/PROJECT_PASSPORT.md](docs/PROJECT_PASSPORT.md)).
- Data Governance: каталог данных, MDM, автоматизированный lineage/contract-контроль,
  `foreign_keys=ON`/PostgreSQL и проверка качества данных на пилоте
  (правила и контракты: [docs/DATA_GOVERNANCE.md](docs/DATA_GOVERNANCE.md),
  [docs/DATA_QUALITY.md](docs/DATA_QUALITY.md), [docs/DATA_DICTIONARY.md](docs/DATA_DICTIONARY.md)).

## Документация

- [docs/INITIATIVE_CARD.md](docs/INITIATIVE_CARD.md) — карточка инициативы.
- [docs/PROJECT_PASSPORT.md](docs/PROJECT_PASSPORT.md) — обезличенный паспорт ИТ-проекта (пилот).
- [docs/PROCESS_MINING_SPEC.md](docs/PROCESS_MINING_SPEC.md) — process mining: event log, DDL, метрики.
- [docs/AS_IS_TO_BE.md](docs/AS_IS_TO_BE.md) — AS-IS → TO-BE: процесс ТО, данные, каналы связи, интерфейсы.
- [docs/ROI_MODEL.md](docs/ROI_MODEL.md) — гипотетическая ROI-модель пилота, допущения и оговорки.
- [docs/DATA_GOVERNANCE.md](docs/DATA_GOVERNANCE.md) — управление данными: роли, домены, lineage, data contract.
- [docs/DATA_QUALITY.md](docs/DATA_QUALITY.md) — правила качества данных, SQL- и pytest-контроли.
- [docs/DATA_DICTIONARY.md](docs/DATA_DICTIONARY.md) — словарь данных: поля, типы, ограничения, справочники кодов.
- [docs/RACI.md](docs/RACI.md) — матрица ответственности процесса ТО.
- [docs/equipment/](docs/equipment/) — документы оборудования: БУ, паспорта и руководства
  УНБТ-1180L1 / УНБТ-950L, Derrick Premium 250, ШН-150, сводные таблицы.
- [docs/GLOSSARY.md](docs/GLOSSARY.md) — глоссарий терминов (EN/RU).
- [docs/SPEC.md](docs/SPEC.md) — ФТТ, модель данных и контракты.
- [docs/API.md](docs/API.md) — эндпоинты и примеры.
- [docs/CODE_TOUR.md](docs/CODE_TOUR.md) — как читать проект за 10 минут.
- [docs/TEST_SCENARIOS.md](docs/TEST_SCENARIOS.md) — ПМИ и UAT.
- [docs/DECISIONS.md](docs/DECISIONS.md) — ADR.
- [docs/PROGRESS.md](docs/PROGRESS.md) — журнал этапов.
- [AGENTS.md](AGENTS.md) — правила работы с репозиторием.

## Адаптация под другое оборудование

Предметная область MVP — буровая (насосный блок УНБТ-950L / Derrick Premium 250 /
ШН-150). Домен не «зашит» в архитектуру: `Equipment`, `Regulation` и `Measurement`
универсальны. Для другого оборудования достаточно заменить `data/synthetic/*.json`
(модели, `type`/`role`, регламенты, сценарий), коды `ParameterCode` и подписи в
`app/web/labels.py` — API и сервисы останутся прежними. После правок моделей
пересоздайте схему: `python scripts/init_db.py --reset`.

## Структура

```text
app/        FastAPI, модели, схемы, API, сервисы, веб-дашборд, шаблоны
data/       synthetic/*.json и локальная demo.db (не коммитится)
docs/       BRD, SPEC, AS-IS/TO-BE, ROI, Data Governance/DQ/Dictionary, RACI,
            PROCESS_MINING_SPEC, PROJECT_PASSPORT, API, ADR, ПМИ, CODE_TOUR, PROGRESS,
            equipment/ (паспорта и руководства насосного блока)
scripts/    init_db.py, simulate_dynamics.py, generate_history.py, generate_manuals.py
tests/      pytest: модели, API, мониторинг, демо, process mining, фоновые задачи
```
