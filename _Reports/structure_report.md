# Структура папки: drilling-monitoring-mvp

**Полный путь:** ``C:\Users\MI\Desktop\drilling-monitoring-mvp``

**Дата отчёта:** 2026-12-20 14:31:32

**Исключённые паттерны:** ``\.venv|\.git\\|\.git$|__pycache__|\.pytest_cache|\.ruff_cache|\.github\\modernize|\.pyc$``

---

## Общая сводка

| Показатель | Значение |
|---|---|
| Всего файлов | 244 |
| Общий размер | 7,94 MB |
| Папок верхнего уровня | 8 |
| Файлов в корне | 18 |

---

## Разбивка по форматам

| Формат | Файлов | Размер | % от объёма |
|---|---:|---:|---:|
| `.db` | 1 | 5,68 MB | 71,5% |
| `.md` | 58 | 827,90 KB | 10,2% |
| `.log` | 1 | 452,58 KB | 5,6% |
| `.py` | 106 | 385,70 KB | 4,7% |
| `.png` | 3 | 254,88 KB | 3,1% |
| `.json` | 13 | 200,79 KB | 2,5% |
| `.yml` | 17 | 55,75 KB | 0,7% |
| `.coverage` | 1 | 52,00 KB | 0,6% |
| `.html` | 17 | 44,45 KB | 0,5% |
| `.ps1` | 2 | 16,76 KB | 0,2% |
| `.css` | 2 | 13,98 KB | 0,2% |
| `.example` | 2 | 2,74 KB | 0,0% |
| `.pdf` | 3 | 2,16 KB | 0,0% |
| `.yaml` | 3 | 2,00 KB | 0,0% |
| `(без)` | 3 | 1,86 KB | 0,0% |
| `.gitignore` | 4 | 1,50 KB | 0,0% |
| `.toml` | 2 | 673 B | 0,0% |
| `.svg` | 1 | 505 B | 0,0% |
| `.txt` | 2 | 399 B | 0,0% |
| `.gitattributes` | 1 | 211 B | 0,0% |
| `.dockerignore` | 2 | 160 B | 0,0% |

---

## Топ-10 крупнейших файлов

| # | Размер | Файл |
|---:|---:|---|
| 1 | 5,68 MB | `.\data\demo.db` |
| 2 | 452,58 KB | `.\.playwright-mcp\console-2026-12-14T19-51-41-182Z.log` |
| 3 | 176,57 KB | `.\data\synthetic\measurements_history.json` |
| 4 | 85,14 KB | `.\docs\assets\dashboard-dark.png` |
| 5 | 84,87 KB | `.\app\static\og-image.png` |
| 6 | 84,87 KB | `.\docs\assets\dashboard-light.png` |
| 7 | 52,00 KB | `.\.coverage` |
| 8 | 47,37 KB | `.\docs\PROGRESS.md` |
| 9 | 39,98 KB | `.\docs\AUDIT_2026-12-20.md` |
| 10 | 37,59 KB | `.\docs\GLOSSARY.md` |

---

## Разбивка по папкам верхнего уровня

| Папка | Файлов | Размер |
|---|---:|---:|
| `.github` | 2 | 1,57 KB |
| `.kilo` | 88 | 331,22 KB |
| `.playwright-mcp` | 15 | 505,21 KB |
| `app` | 55 | 247,14 KB |
| `data` | 7 | 5,87 MB |
| `docs` | 39 | 819,51 KB |
| `scripts` | 4 | 12,32 KB |
| `tests` | 16 | 113,35 KB |
| `(файлы в корне)` | 18 | 90,07 KB |

---

## Дерево файлов

```text
├── [.github]
│   ├── [workflows]
│   │   └── ci.yml  —  1,37 KB  [.yml]
│   └── dependabot.yml  —  206 B  [.yml]
├── [.kilo]
│   ├── [worktrees]
│   │   └── [jungle-broccoli]
│   │       ├── [.github]
│   │       │   └── [workflows]
│   │       │       └── ci.yml  —  613 B  [.yml]
│   │       ├── [app]
│   │       │   ├── [api]
│   │       │   │   ├── __init__.py  —  0 B  [.py]
│   │       │   │   ├── demo.py  —  1,07 KB  [.py]
│   │       │   │   ├── deps.py  —  833 B  [.py]
│   │       │   │   ├── equipment.py  —  4,01 KB  [.py]
│   │       │   │   ├── measurements.py  —  2,16 KB  [.py]
│   │       │   │   ├── status.py  —  1,21 KB  [.py]
│   │       │   │   └── tasks.py  —  3,47 KB  [.py]
│   │       │   ├── [models]
│   │       │   │   ├── __init__.py  —  496 B  [.py]
│   │       │   │   ├── common.py  —  529 B  [.py]
│   │       │   │   ├── equipment.py  —  2,78 KB  [.py]
│   │       │   │   ├── history.py  —  1,26 KB  [.py]
│   │       │   │   ├── measurement.py  —  1,42 KB  [.py]
│   │       │   │   ├── regulation.py  —  1,57 KB  [.py]
│   │       │   │   ├── rig.py  —  721 B  [.py]
│   │       │   │   └── task.py  —  2,73 KB  [.py]
│   │       │   ├── [schemas]
│   │       │   │   ├── __init__.py  —  0 B  [.py]
│   │       │   │   ├── common.py  —  723 B  [.py]
│   │       │   │   ├── equipment.py  —  1,29 KB  [.py]
│   │       │   │   ├── measurement.py  —  844 B  [.py]
│   │       │   │   └── task.py  —  1,46 KB  [.py]
│   │       │   ├── [services]
│   │       │   │   ├── __init__.py  —  0 B  [.py]
│   │       │   │   ├── demo.py  —  2,62 KB  [.py]
│   │       │   │   ├── monitoring.py  —  11,77 KB  [.py]
│   │       │   │   ├── retention.py  —  2,00 KB  [.py]
│   │       │   │   ├── seed.py  —  6,11 KB  [.py]
│   │       │   │   └── simulator.py  —  5,38 KB  [.py]
│   │       │   ├── [static]
│   │       │   │   └── style.css  —  3,89 KB  [.css]
│   │       │   ├── [templates]
│   │       │   │   ├── _active_tasks.html  —  835 B  [.html]
│   │       │   │   ├── _equipment_table.html  —  1,11 KB  [.html]
│   │       │   │   ├── _events_log.html  —  815 B  [.html]
│   │       │   │   ├── 404.html  —  374 B  [.html]
│   │       │   │   ├── base.html  —  2,75 KB  [.html]
│   │       │   │   ├── dashboard.html  —  3,19 KB  [.html]
│   │       │   │   ├── equipment.html  —  5,84 KB  [.html]
│   │       │   │   └── placeholder.html  —  529 B  [.html]
│   │       │   ├── [web]
│   │       │   │   ├── __init__.py  —  0 B  [.py]
│   │       │   │   ├── dashboard.py  —  13,86 KB  [.py]
│   │       │   │   └── labels.py  —  2,51 KB  [.py]
│   │       │   ├── __init__.py  —  77 B  [.py]
│   │       │   ├── config.py  —  1,37 KB  [.py]
│   │       │   ├── database.py  —  1,66 KB  [.py]
│   │       │   └── main.py  —  3,49 KB  [.py]
│   │       ├── [data]
│   │       │   └── [synthetic]
│   │       │       ├── equipment.json  —  1,07 KB  [.json]
│   │       │       ├── maintenance_history.json  —  580 B  [.json]
│   │       │       ├── measurements_scenario.json  —  878 B  [.json]
│   │       │       ├── regulations.json  —  1,24 KB  [.json]
│   │       │       └── rig.json  —  69 B  [.json]
│   │       ├── [docs]
│   │       │   ├── API.md  —  5,43 KB  [.md]
│   │       │   ├── BRD.md  —  15,41 KB  [.md]
│   │       │   ├── CHEATSHEET_THEORY.md  —  9,26 KB  [.md]
│   │       │   ├── CODE_TOUR.md  —  2,96 KB  [.md]
│   │       │   ├── CONTEXT.md  —  4,41 KB  [.md]
│   │       │   ├── DECISIONS.md  —  10,04 KB  [.md]
│   │       │   ├── DIAGRAMS.md  —  7,22 KB  [.md]
│   │       │   ├── GLOSSARY.md  —  7,90 KB  [.md]
│   │       │   ├── INITIATIVE_CARD.md  —  10,86 KB  [.md]
│   │       │   ├── INTERVIEW_PROTOCOL.md  —  10,88 KB  [.md]
│   │       │   ├── PLAN.md  —  3,71 KB  [.md]
│   │       │   ├── PROGRESS.md  —  16,37 KB  [.md]
│   │       │   ├── SPEC.md  —  21,69 KB  [.md]
│   │       │   ├── TEST_SCENARIOS.md  —  10,69 KB  [.md]
│   │       │   ├── USE_CASES.md  —  4,12 KB  [.md]
│   │       │   └── USER_STORIES.md  —  6,56 KB  [.md]
│   │       ├── [scripts]
│   │       │   ├── init_db.py  —  1,95 KB  [.py]
│   │       │   └── simulate_dynamics.py  —  2,23 KB  [.py]
│   │       ├── [tests]
│   │       │   ├── __init__.py  —  0 B  [.py]
│   │       │   ├── conftest.py  —  4,60 KB  [.py]
│   │       │   ├── test_api.py  —  10,58 KB  [.py]
│   │       │   ├── test_db.py  —  2,06 KB  [.py]
│   │       │   ├── test_health.py  —  932 B  [.py]
│   │       │   ├── test_models.py  —  6,80 KB  [.py]
│   │       │   ├── test_monitoring.py  —  13,75 KB  [.py]
│   │       │   ├── test_retention.py  —  2,14 KB  [.py]
│   │       │   ├── test_seed.py  —  4,27 KB  [.py]
│   │       │   ├── test_simulator.py  —  2,58 KB  [.py]
│   │       │   └── test_web.py  —  8,39 KB  [.py]
│   │       ├── .dockerignore  —  80 B  [.dockerignore]
│   │       ├── .env.example  —  983 B  [.example]
│   │       ├── .gitignore  —  721 B  [.gitignore]
│   │       ├── AGENTS.md  —  4,87 KB  [.md]
│   │       ├── Dockerfile  —  308 B  [(без)]
│   │       ├── pyproject.toml  —  231 B  [.toml]
│   │       ├── README.md  —  3,98 KB  [.md]
│   │       ├── render.yaml  —  744 B  [.yaml]
│   │       ├── report.ps1  —  8,33 KB  [.ps1]
│   │       └── requirements.txt  —  209 B  [.txt]
│   └── .gitignore  —  107 B  [.gitignore]
├── [.playwright-mcp]
│   ├── .gitignore  —  2 B  [.gitignore]
│   ├── console-2026-12-14T19-51-41-182Z.log  —  452,58 KB  [.log]
│   ├── page-2026-12-14T15-41-16-051Z.yml  —  3,34 KB  [.yml]
│   ├── page-2026-12-14T15-41-31-949Z.yml  —  4,23 KB  [.yml]
│   ├── page-2026-12-14T15-41-31-982Z.yml  —  4,23 KB  [.yml]
│   ├── page-2026-12-14T15-41-45-369Z.yml  —  4,25 KB  [.yml]
│   ├── page-2026-12-14T15-41-46-407Z.yml  —  4,25 KB  [.yml]
│   ├── page-2026-12-14T15-43-03-518Z.yml  —  2,61 KB  [.yml]
│   ├── page-2026-12-14T15-43-05-541Z.yml  —  2,61 KB  [.yml]
│   ├── page-2026-12-14T15-43-30-587Z.yml  —  2,64 KB  [.yml]
│   ├── page-2026-12-14T15-43-32-609Z.yml  —  2,64 KB  [.yml]
│   ├── page-2026-12-14T19-47-07-083Z.yml  —  0 B  [.yml]
│   ├── page-2026-12-14T19-51-36-656Z.yml  —  7,09 KB  [.yml]
│   ├── page-2026-12-14T19-51-41-366Z.yml  —  7,34 KB  [.yml]
│   └── page-2026-12-14T19-51-51-888Z.yml  —  7,41 KB  [.yml]
├── [app]
│   ├── [api]
│   │   ├── __init__.py  —  0 B  [.py]
│   │   ├── demo.py  —  1,04 KB  [.py]
│   │   ├── deps.py  —  812 B  [.py]
│   │   ├── equipment.py  —  4,22 KB  [.py]
│   │   ├── measurements.py  —  2,98 KB  [.py]
│   │   ├── process.py  —  1,29 KB  [.py]
│   │   ├── status.py  —  1,18 KB  [.py]
│   │   └── tasks.py  —  4,89 KB  [.py]
│   ├── [models]
│   │   ├── __init__.py  —  535 B  [.py]
│   │   ├── common.py  —  515 B  [.py]
│   │   ├── equipment.py  —  2,83 KB  [.py]
│   │   ├── event.py  —  1,84 KB  [.py]
│   │   ├── history.py  —  1,23 KB  [.py]
│   │   ├── measurement.py  —  1,44 KB  [.py]
│   │   ├── regulation.py  —  1,54 KB  [.py]
│   │   ├── rig.py  —  700 B  [.py]
│   │   └── task.py  —  3,20 KB  [.py]
│   ├── [schemas]
│   │   ├── __init__.py  —  0 B  [.py]
│   │   ├── common.py  —  942 B  [.py]
│   │   ├── equipment.py  —  1,27 KB  [.py]
│   │   ├── measurement.py  —  812 B  [.py]
│   │   ├── process.py  —  494 B  [.py]
│   │   └── task.py  —  1,41 KB  [.py]
│   ├── [services]
│   │   ├── __init__.py  —  0 B  [.py]
│   │   ├── demo.py  —  3,62 KB  [.py]
│   │   ├── event_log.py  —  772 B  [.py]
│   │   ├── monitoring.py  —  12,98 KB  [.py]
│   │   ├── process_analytics.py  —  5,14 KB  [.py]
│   │   ├── resilience.py  —  1,67 KB  [.py]
│   │   ├── retention.py  —  2,80 KB  [.py]
│   │   ├── seed.py  —  9,25 KB  [.py]
│   │   └── simulator.py  —  13,88 KB  [.py]
│   ├── [static]
│   │   ├── [manuals]
│   │   │   ├── pump_de250.pdf  —  753 B  [.pdf]
│   │   │   ├── pump_shn150.pdf  —  727 B  [.pdf]
│   │   │   └── pump_unbt950.pdf  —  729 B  [.pdf]
│   │   ├── favicon.svg  —  505 B  [.svg]
│   │   ├── og-image.png  —  84,87 KB  [.png]
│   │   └── style.css  —  10,08 KB  [.css]
│   ├── [templates]
│   │   ├── _active_tasks.html  —  883 B  [.html]
│   │   ├── _equipment_table.html  —  2,29 KB  [.html]
│   │   ├── _events_log.html  —  775 B  [.html]
│   │   ├── _process_card.html  —  1,60 KB  [.html]
│   │   ├── 404.html  —  376 B  [.html]
│   │   ├── base.html  —  4,27 KB  [.html]
│   │   ├── dashboard.html  —  8,37 KB  [.html]
│   │   ├── equipment.html  —  8,00 KB  [.html]
│   │   └── placeholder.html  —  2,56 KB  [.html]
│   ├── [web]
│   │   ├── __init__.py  —  0 B  [.py]
│   │   ├── dashboard.py  —  18,81 KB  [.py]
│   │   └── labels.py  —  4,37 KB  [.py]
│   ├── __init__.py  —  77 B  [.py]
│   ├── config.py  —  2,33 KB  [.py]
│   ├── database.py  —  2,07 KB  [.py]
│   ├── logging_config.py  —  1,01 KB  [.py]
│   └── main.py  —  6,63 KB  [.py]
├── [data]
│   ├── [synthetic]
│   │   ├── equipment.json  —  1,45 KB  [.json]
│   │   ├── maintenance_history.json  —  1,14 KB  [.json]
│   │   ├── measurements_history.json  —  176,57 KB  [.json]
│   │   ├── measurements_scenario.json  —  9,76 KB  [.json]
│   │   ├── regulations.json  —  7,56 KB  [.json]
│   │   └── rig.json  —  63 B  [.json]
│   └── demo.db  —  5,68 MB  [.db]
├── [docs]
│   ├── [assets]
│   │   ├── dashboard-dark.png  —  85,14 KB  [.png]
│   │   └── dashboard-light.png  —  84,87 KB  [.png]
│   ├── [equipment]
│   │   ├── 01_bu_uralmash_3000_euk1m_equipment_list.md  —  13,12 KB  [.md]
│   │   ├── 02_bu_uralmash_5000eu1_passport.md  —  8,08 KB  [.md]
│   │   ├── 03_tz_modernization_uralmash_3000.md  —  11,22 KB  [.md]
│   │   ├── 04_safety_instruction_pumps.md  —  23,46 KB  [.md]
│   │   ├── 05_pump_unbt_1180l1_passport.md  —  5,95 KB  [.md]
│   │   ├── 06_pump_unbt_1180l1_re.md  —  9,30 KB  [.md]
│   │   ├── 07_pump_unbt_950l_re.md  —  10,32 KB  [.md]
│   │   ├── 08_pump_unbt_950_spec.md  —  8,60 KB  [.md]
│   │   ├── 09_pump_derrick_premium_250_re.md  —  15,98 KB  [.md]
│   │   └── 10_pumps_misc_tables.md  —  8,87 KB  [.md]
│   ├── API.md  —  11,76 KB  [.md]
│   ├── AS_IS_TO_BE.md  —  15,86 KB  [.md]
│   ├── AUDIT_2026-12-20.md  —  39,98 KB  [.md]
│   ├── BRD.md  —  16,12 KB  [.md]
│   ├── CHEATSHEET_THEORY.md  —  9,26 KB  [.md]
│   ├── CHECKLIST.md  —  31,29 KB  [.md]
│   ├── CHECKLIST_STATUS.md  —  21,83 KB  [.md]
│   ├── CODE_TOUR.md  —  8,06 KB  [.md]
│   ├── CONTEXT.md  —  4,47 KB  [.md]
│   ├── DATA_DICTIONARY.md  —  29,47 KB  [.md]
│   ├── DATA_GOVERNANCE.md  —  33,91 KB  [.md]
│   ├── DATA_QUALITY.md  —  34,81 KB  [.md]
│   ├── DECISIONS.md  —  33,96 KB  [.md]
│   ├── DIAGRAMS.md  —  11,65 KB  [.md]
│   ├── GLOSSARY.md  —  37,59 KB  [.md]
│   ├── INITIATIVE_CARD.md  —  12,91 KB  [.md]
│   ├── INTERVIEW_PROTOCOL.md  —  10,93 KB  [.md]
│   ├── PLAN.md  —  8,99 KB  [.md]
│   ├── PROCESS_MINING_SPEC.md  —  23,34 KB  [.md]
│   ├── PROGRESS.md  —  47,37 KB  [.md]
│   ├── PROJECT_PASSPORT.md  —  13,07 KB  [.md]
│   ├── RACI.md  —  10,65 KB  [.md]
│   ├── ROI_MODEL.md  —  11,26 KB  [.md]
│   ├── SPEC.md  —  29,79 KB  [.md]
│   ├── TEST_SCENARIOS.md  —  15,52 KB  [.md]
│   ├── USE_CASES.md  —  4,12 KB  [.md]
│   └── USER_STORIES.md  —  6,62 KB  [.md]
├── [scripts]
│   ├── generate_history.py  —  5,13 KB  [.py]
│   ├── generate_manuals.py  —  2,97 KB  [.py]
│   ├── init_db.py  —  2,05 KB  [.py]
│   └── simulate_dynamics.py  —  2,17 KB  [.py]
├── [tests]
│   ├── __init__.py  —  0 B  [.py]
│   ├── conftest.py  —  5,89 KB  [.py]
│   ├── test_api.py  —  13,16 KB  [.py]
│   ├── test_db.py  —  3,49 KB  [.py]
│   ├── test_health.py  —  1015 B  [.py]
│   ├── test_integrity.py  —  9,49 KB  [.py]
│   ├── test_lifespan.py  —  6,42 KB  [.py]
│   ├── test_models.py  —  7,06 KB  [.py]
│   ├── test_monitoring.py  —  13,85 KB  [.py]
│   ├── test_process.py  —  9,30 KB  [.py]
│   ├── test_resilience.py  —  2,19 KB  [.py]
│   ├── test_retention.py  —  3,34 KB  [.py]
│   ├── test_security.py  —  3,16 KB  [.py]
│   ├── test_seed.py  —  9,03 KB  [.py]
│   ├── test_simulator.py  —  8,35 KB  [.py]
│   └── test_web.py  —  17,62 KB  [.py]
├── .coverage  —  52,00 KB  [.coverage]
├── .dockerignore  —  80 B  [.dockerignore]
├── .env.example  —  1,78 KB  [.example]
├── .gitattributes  —  211 B  [.gitattributes]
├── .gitignore  —  708 B  [.gitignore]
├── .markdownlint.json  —  156 B  [.json]
├── .pre-commit-config.yaml  —  128 B  [.yaml]
├── AGENTS.md  —  5,30 KB  [.md]
├── docker-compose.yml  —  966 B  [.yml]
├── Dockerfile  —  507 B  [(без)]
├── LICENSE  —  1,07 KB  [(без)]
├── opencode.json  —  304 B  [.json]
├── pyproject.toml  —  442 B  [.toml]
├── README.md  —  12,84 KB  [.md]
├── render.yaml  —  1,14 KB  [.yaml]
├── report.ps1  —  8,43 KB  [.ps1]
├── requirements.txt  —  190 B  [.txt]
└── SECURITY.md  —  3,91 KB  [.md]
```

---

## Полный список файлов

| Файл | Формат | Размер | Изменён |
|---|---|---:|---|
| `.\.coverage` | `.coverage` | 52,00 KB | 2026-12-20 14:07 |
| `.\.dockerignore` | `.dockerignore` | 80 B | 2026-12-14 13:51 |
| `.\.env.example` | `.example` | 1,78 KB | 2026-12-18 16:57 |
| `.\.gitattributes` | `.gitattributes` | 211 B | 2026-12-14 23:38 |
| `.\.github\dependabot.yml` | `.yml` | 206 B | 2026-12-14 22:48 |
| `.\.github\workflows\ci.yml` | `.yml` | 1,37 KB | 2026-12-18 14:47 |
| `.\.gitignore` | `.gitignore` | 708 B | 2026-12-14 22:28 |
| `.\.kilo\.gitignore` | `.gitignore` | 107 B | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\.dockerignore` | `.dockerignore` | 80 B | 2026-12-14 16:56 |
| `.\.kilo\worktrees\jungle-broccoli\.env.example` | `.example` | 983 B | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\.github\workflows\ci.yml` | `.yml` | 613 B | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\.gitignore` | `.gitignore` | 721 B | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\AGENTS.md` | `.md` | 4,87 KB | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\app\__init__.py` | `.py` | 77 B | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\app\api\__init__.py` | `.py` | 0 B | 2026-12-14 16:56 |
| `.\.kilo\worktrees\jungle-broccoli\app\api\demo.py` | `.py` | 1,07 KB | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\app\api\deps.py` | `.py` | 833 B | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\app\api\equipment.py` | `.py` | 4,01 KB | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\app\api\measurements.py` | `.py` | 2,16 KB | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\app\api\status.py` | `.py` | 1,21 KB | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\app\api\tasks.py` | `.py` | 3,47 KB | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\app\config.py` | `.py` | 1,37 KB | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\app\database.py` | `.py` | 1,66 KB | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\app\main.py` | `.py` | 3,49 KB | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\app\models\__init__.py` | `.py` | 496 B | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\app\models\common.py` | `.py` | 529 B | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\app\models\equipment.py` | `.py` | 2,78 KB | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\app\models\history.py` | `.py` | 1,26 KB | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\app\models\measurement.py` | `.py` | 1,42 KB | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\app\models\regulation.py` | `.py` | 1,57 KB | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\app\models\rig.py` | `.py` | 721 B | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\app\models\task.py` | `.py` | 2,73 KB | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\app\schemas\__init__.py` | `.py` | 0 B | 2026-12-14 16:56 |
| `.\.kilo\worktrees\jungle-broccoli\app\schemas\common.py` | `.py` | 723 B | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\app\schemas\equipment.py` | `.py` | 1,29 KB | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\app\schemas\measurement.py` | `.py` | 844 B | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\app\schemas\task.py` | `.py` | 1,46 KB | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\app\services\__init__.py` | `.py` | 0 B | 2026-12-14 16:56 |
| `.\.kilo\worktrees\jungle-broccoli\app\services\demo.py` | `.py` | 2,62 KB | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\app\services\monitoring.py` | `.py` | 11,77 KB | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\app\services\retention.py` | `.py` | 2,00 KB | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\app\services\seed.py` | `.py` | 6,11 KB | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\app\services\simulator.py` | `.py` | 5,38 KB | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\app\static\style.css` | `.css` | 3,89 KB | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\app\templates\_active_tasks.html` | `.html` | 835 B | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\app\templates\_equipment_table.html` | `.html` | 1,11 KB | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\app\templates\_events_log.html` | `.html` | 815 B | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\app\templates\404.html` | `.html` | 374 B | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\app\templates\base.html` | `.html` | 2,75 KB | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\app\templates\dashboard.html` | `.html` | 3,19 KB | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\app\templates\equipment.html` | `.html` | 5,84 KB | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\app\templates\placeholder.html` | `.html` | 529 B | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\app\web\__init__.py` | `.py` | 0 B | 2026-12-14 16:56 |
| `.\.kilo\worktrees\jungle-broccoli\app\web\dashboard.py` | `.py` | 13,86 KB | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\app\web\labels.py` | `.py` | 2,51 KB | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\data\synthetic\equipment.json` | `.json` | 1,07 KB | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\data\synthetic\maintenance_history.json` | `.json` | 580 B | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\data\synthetic\measurements_scenario.json` | `.json` | 878 B | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\data\synthetic\regulations.json` | `.json` | 1,24 KB | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\data\synthetic\rig.json` | `.json` | 69 B | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\Dockerfile` | `(без)` | 308 B | 2026-12-14 16:56 |
| `.\.kilo\worktrees\jungle-broccoli\docs\API.md` | `.md` | 5,43 KB | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\docs\BRD.md` | `.md` | 15,41 KB | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\docs\CHEATSHEET_THEORY.md` | `.md` | 9,26 KB | 2026-12-14 16:56 |
| `.\.kilo\worktrees\jungle-broccoli\docs\CODE_TOUR.md` | `.md` | 2,96 KB | 2026-12-14 16:56 |
| `.\.kilo\worktrees\jungle-broccoli\docs\CONTEXT.md` | `.md` | 4,41 KB | 2026-12-14 16:56 |
| `.\.kilo\worktrees\jungle-broccoli\docs\DECISIONS.md` | `.md` | 10,04 KB | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\docs\DIAGRAMS.md` | `.md` | 7,22 KB | 2026-12-14 16:56 |
| `.\.kilo\worktrees\jungle-broccoli\docs\GLOSSARY.md` | `.md` | 7,90 KB | 2026-12-14 16:56 |
| `.\.kilo\worktrees\jungle-broccoli\docs\INITIATIVE_CARD.md` | `.md` | 10,86 KB | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\docs\INTERVIEW_PROTOCOL.md` | `.md` | 10,88 KB | 2026-12-14 16:56 |
| `.\.kilo\worktrees\jungle-broccoli\docs\PLAN.md` | `.md` | 3,71 KB | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\docs\PROGRESS.md` | `.md` | 16,37 KB | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\docs\SPEC.md` | `.md` | 21,69 KB | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\docs\TEST_SCENARIOS.md` | `.md` | 10,69 KB | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\docs\USE_CASES.md` | `.md` | 4,12 KB | 2026-12-14 16:56 |
| `.\.kilo\worktrees\jungle-broccoli\docs\USER_STORIES.md` | `.md` | 6,56 KB | 2026-12-14 16:56 |
| `.\.kilo\worktrees\jungle-broccoli\pyproject.toml` | `.toml` | 231 B | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\README.md` | `.md` | 3,98 KB | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\render.yaml` | `.yaml` | 744 B | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\report.ps1` | `.ps1` | 8,33 KB | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\requirements.txt` | `.txt` | 209 B | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\scripts\init_db.py` | `.py` | 1,95 KB | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\scripts\simulate_dynamics.py` | `.py` | 2,23 KB | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\tests\__init__.py` | `.py` | 0 B | 2026-12-14 16:56 |
| `.\.kilo\worktrees\jungle-broccoli\tests\conftest.py` | `.py` | 4,60 KB | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\tests\test_api.py` | `.py` | 10,58 KB | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\tests\test_db.py` | `.py` | 2,06 KB | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\tests\test_health.py` | `.py` | 932 B | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\tests\test_models.py` | `.py` | 6,80 KB | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\tests\test_monitoring.py` | `.py` | 13,75 KB | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\tests\test_retention.py` | `.py` | 2,14 KB | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\tests\test_seed.py` | `.py` | 4,27 KB | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\tests\test_simulator.py` | `.py` | 2,58 KB | 2026-12-14 22:20 |
| `.\.kilo\worktrees\jungle-broccoli\tests\test_web.py` | `.py` | 8,39 KB | 2026-12-14 22:20 |
| `.\.markdownlint.json` | `.json` | 156 B | 2026-12-14 15:41 |
| `.\.playwright-mcp\.gitignore` | `.gitignore` | 2 B | 2026-12-14 18:41 |
| `.\.playwright-mcp\console-2026-12-14T19-51-41-182Z.log` | `.log` | 452,58 KB | 2026-12-14 23:51 |
| `.\.playwright-mcp\page-2026-12-14T15-41-16-051Z.yml` | `.yml` | 3,34 KB | 2026-12-14 18:41 |
| `.\.playwright-mcp\page-2026-12-14T15-41-31-949Z.yml` | `.yml` | 4,23 KB | 2026-12-14 18:41 |
| `.\.playwright-mcp\page-2026-12-14T15-41-31-982Z.yml` | `.yml` | 4,23 KB | 2026-12-14 18:41 |
| `.\.playwright-mcp\page-2026-12-14T15-41-45-369Z.yml` | `.yml` | 4,25 KB | 2026-12-14 18:41 |
| `.\.playwright-mcp\page-2026-12-14T15-41-46-407Z.yml` | `.yml` | 4,25 KB | 2026-12-14 18:41 |
| `.\.playwright-mcp\page-2026-12-14T15-43-03-518Z.yml` | `.yml` | 2,61 KB | 2026-12-14 18:43 |
| `.\.playwright-mcp\page-2026-12-14T15-43-05-541Z.yml` | `.yml` | 2,61 KB | 2026-12-14 18:43 |
| `.\.playwright-mcp\page-2026-12-14T15-43-30-587Z.yml` | `.yml` | 2,64 KB | 2026-12-14 18:43 |
| `.\.playwright-mcp\page-2026-12-14T15-43-32-609Z.yml` | `.yml` | 2,64 KB | 2026-12-14 18:43 |
| `.\.playwright-mcp\page-2026-12-14T19-47-07-083Z.yml` | `.yml` | 0 B | 2026-12-14 22:47 |
| `.\.playwright-mcp\page-2026-12-14T19-51-36-656Z.yml` | `.yml` | 7,09 KB | 2026-12-14 22:51 |
| `.\.playwright-mcp\page-2026-12-14T19-51-41-366Z.yml` | `.yml` | 7,34 KB | 2026-12-14 22:51 |
| `.\.playwright-mcp\page-2026-12-14T19-51-51-888Z.yml` | `.yml` | 7,41 KB | 2026-12-14 22:51 |
| `.\.pre-commit-config.yaml` | `.yaml` | 128 B | 2026-12-14 22:48 |
| `.\AGENTS.md` | `.md` | 5,30 KB | 2026-12-18 14:29 |
| `.\app\__init__.py` | `.py` | 77 B | 2026-12-14 17:59 |
| `.\app\api\__init__.py` | `.py` | 0 B | 2026-12-14 13:48 |
| `.\app\api\demo.py` | `.py` | 1,04 KB | 2026-12-14 18:38 |
| `.\app\api\deps.py` | `.py` | 812 B | 2026-12-14 18:23 |
| `.\app\api\equipment.py` | `.py` | 4,22 KB | 2026-12-18 14:13 |
| `.\app\api\measurements.py` | `.py` | 2,98 KB | 2026-12-14 22:47 |
| `.\app\api\process.py` | `.py` | 1,29 KB | 2026-12-14 22:27 |
| `.\app\api\status.py` | `.py` | 1,18 KB | 2026-12-14 18:23 |
| `.\app\api\tasks.py` | `.py` | 4,89 KB | 2026-12-20 14:29 |
| `.\app\config.py` | `.py` | 2,33 KB | 2026-12-20 14:26 |
| `.\app\database.py` | `.py` | 2,07 KB | 2026-12-20 14:29 |
| `.\app\logging_config.py` | `.py` | 1,01 KB | 2026-12-14 22:27 |
| `.\app\main.py` | `.py` | 6,63 KB | 2026-12-20 14:26 |
| `.\app\models\__init__.py` | `.py` | 535 B | 2026-12-14 22:27 |
| `.\app\models\common.py` | `.py` | 515 B | 2026-12-14 18:23 |
| `.\app\models\equipment.py` | `.py` | 2,83 KB | 2026-12-18 14:13 |
| `.\app\models\event.py` | `.py` | 1,84 KB | 2026-12-14 22:27 |
| `.\app\models\history.py` | `.py` | 1,23 KB | 2026-12-14 17:36 |
| `.\app\models\measurement.py` | `.py` | 1,44 KB | 2026-12-14 22:47 |
| `.\app\models\regulation.py` | `.py` | 1,54 KB | 2026-12-14 17:36 |
| `.\app\models\rig.py` | `.py` | 700 B | 2026-12-14 17:36 |
| `.\app\models\task.py` | `.py` | 3,20 KB | 2026-12-20 14:29 |
| `.\app\schemas\__init__.py` | `.py` | 0 B | 2026-12-14 13:48 |
| `.\app\schemas\common.py` | `.py` | 942 B | 2026-12-18 14:13 |
| `.\app\schemas\equipment.py` | `.py` | 1,27 KB | 2026-12-18 14:13 |
| `.\app\schemas\measurement.py` | `.py` | 812 B | 2026-12-14 18:23 |
| `.\app\schemas\process.py` | `.py` | 494 B | 2026-12-14 22:27 |
| `.\app\schemas\task.py` | `.py` | 1,41 KB | 2026-12-14 18:23 |
| `.\app\services\__init__.py` | `.py` | 0 B | 2026-12-14 13:48 |
| `.\app\services\demo.py` | `.py` | 3,62 KB | 2026-12-20 14:21 |
| `.\app\services\event_log.py` | `.py` | 772 B | 2026-12-14 22:27 |
| `.\app\services\monitoring.py` | `.py` | 12,98 KB | 2026-12-20 14:29 |
| `.\app\services\process_analytics.py` | `.py` | 5,14 KB | 2026-12-14 22:52 |
| `.\app\services\resilience.py` | `.py` | 1,67 KB | 2026-12-14 22:47 |
| `.\app\services\retention.py` | `.py` | 2,80 KB | 2026-12-14 23:29 |
| `.\app\services\seed.py` | `.py` | 9,25 KB | 2026-12-18 14:14 |
| `.\app\services\simulator.py` | `.py` | 13,88 KB | 2026-12-18 16:57 |
| `.\app\static\favicon.svg` | `.svg` | 505 B | 2026-12-18 16:57 |
| `.\app\static\manuals\pump_de250.pdf` | `.pdf` | 753 B | 2026-12-18 14:12 |
| `.\app\static\manuals\pump_shn150.pdf` | `.pdf` | 727 B | 2026-12-18 14:12 |
| `.\app\static\manuals\pump_unbt950.pdf` | `.pdf` | 729 B | 2026-12-18 14:12 |
| `.\app\static\og-image.png` | `.png` | 84,87 KB | 2026-12-14 22:51 |
| `.\app\static\style.css` | `.css` | 10,08 KB | 2026-12-18 16:57 |
| `.\app\templates\_active_tasks.html` | `.html` | 883 B | 2026-12-14 22:35 |
| `.\app\templates\_equipment_table.html` | `.html` | 2,29 KB | 2026-12-18 16:57 |
| `.\app\templates\_events_log.html` | `.html` | 775 B | 2026-12-14 22:35 |
| `.\app\templates\_process_card.html` | `.html` | 1,60 KB | 2026-12-14 22:35 |
| `.\app\templates\404.html` | `.html` | 376 B | 2026-12-14 22:36 |
| `.\app\templates\base.html` | `.html` | 4,27 KB | 2026-12-18 16:57 |
| `.\app\templates\dashboard.html` | `.html` | 8,37 KB | 2026-12-18 16:57 |
| `.\app\templates\equipment.html` | `.html` | 8,00 KB | 2026-12-18 14:13 |
| `.\app\templates\placeholder.html` | `.html` | 2,56 KB | 2026-12-18 16:57 |
| `.\app\web\__init__.py` | `.py` | 0 B | 2026-12-14 13:48 |
| `.\app\web\dashboard.py` | `.py` | 18,81 KB | 2026-12-20 14:26 |
| `.\app\web\labels.py` | `.py` | 4,37 KB | 2026-12-18 16:57 |
| `.\data\demo.db` | `.db` | 5,68 MB | 2026-12-20 14:11 |
| `.\data\synthetic\equipment.json` | `.json` | 1,45 KB | 2026-12-18 14:12 |
| `.\data\synthetic\maintenance_history.json` | `.json` | 1,14 KB | 2026-12-18 14:12 |
| `.\data\synthetic\measurements_history.json` | `.json` | 176,57 KB | 2026-12-18 14:12 |
| `.\data\synthetic\measurements_scenario.json` | `.json` | 9,76 KB | 2026-12-18 14:12 |
| `.\data\synthetic\regulations.json` | `.json` | 7,56 KB | 2026-12-18 14:19 |
| `.\data\synthetic\rig.json` | `.json` | 63 B | 2026-12-14 17:36 |
| `.\docker-compose.yml` | `.yml` | 966 B | 2026-12-18 14:47 |
| `.\Dockerfile` | `(без)` | 507 B | 2026-12-18 14:47 |
| `.\docs\API.md` | `.md` | 11,76 KB | 2026-12-20 14:27 |
| `.\docs\AS_IS_TO_BE.md` | `.md` | 15,86 KB | 2026-12-20 14:24 |
| `.\docs\assets\dashboard-dark.png` | `.png` | 85,14 KB | 2026-12-14 22:51 |
| `.\docs\assets\dashboard-light.png` | `.png` | 84,87 KB | 2026-12-14 22:51 |
| `.\docs\AUDIT_2026-12-20.md` | `.md` | 39,98 KB | 2026-12-20 14:15 |
| `.\docs\BRD.md` | `.md` | 16,12 KB | 2026-12-18 14:23 |
| `.\docs\CHEATSHEET_THEORY.md` | `.md` | 9,26 KB | 2026-12-14 15:44 |
| `.\docs\CHECKLIST.md` | `.md` | 31,29 KB | 2026-12-18 01:04 |
| `.\docs\CHECKLIST_STATUS.md` | `.md` | 21,83 KB | 2026-12-20 14:15 |
| `.\docs\CODE_TOUR.md` | `.md` | 8,06 KB | 2026-12-18 14:47 |
| `.\docs\CONTEXT.md` | `.md` | 4,47 KB | 2026-12-18 13:34 |
| `.\docs\DATA_DICTIONARY.md` | `.md` | 29,47 KB | 2026-12-18 14:23 |
| `.\docs\DATA_GOVERNANCE.md` | `.md` | 33,91 KB | 2026-12-18 14:25 |
| `.\docs\DATA_QUALITY.md` | `.md` | 34,81 KB | 2026-12-18 14:25 |
| `.\docs\DECISIONS.md` | `.md` | 33,96 KB | 2026-12-18 14:28 |
| `.\docs\DIAGRAMS.md` | `.md` | 11,65 KB | 2026-12-18 14:28 |
| `.\docs\equipment\01_bu_uralmash_3000_euk1m_equipment_list.md` | `.md` | 13,12 KB | 2026-12-18 13:07 |
| `.\docs\equipment\02_bu_uralmash_5000eu1_passport.md` | `.md` | 8,08 KB | 2026-12-18 13:00 |
| `.\docs\equipment\03_tz_modernization_uralmash_3000.md` | `.md` | 11,22 KB | 2026-12-18 13:08 |
| `.\docs\equipment\04_safety_instruction_pumps.md` | `.md` | 23,46 KB | 2026-12-18 13:14 |
| `.\docs\equipment\05_pump_unbt_1180l1_passport.md` | `.md` | 5,95 KB | 2026-12-18 13:16 |
| `.\docs\equipment\06_pump_unbt_1180l1_re.md` | `.md` | 9,30 KB | 2026-12-18 13:10 |
| `.\docs\equipment\07_pump_unbt_950l_re.md` | `.md` | 10,32 KB | 2026-12-18 13:12 |
| `.\docs\equipment\08_pump_unbt_950_spec.md` | `.md` | 8,60 KB | 2026-12-18 14:08 |
| `.\docs\equipment\09_pump_derrick_premium_250_re.md` | `.md` | 15,98 KB | 2026-12-18 13:17 |
| `.\docs\equipment\10_pumps_misc_tables.md` | `.md` | 8,87 KB | 2026-12-18 13:15 |
| `.\docs\GLOSSARY.md` | `.md` | 37,59 KB | 2026-12-18 14:26 |
| `.\docs\INITIATIVE_CARD.md` | `.md` | 12,91 KB | 2026-12-18 14:27 |
| `.\docs\INTERVIEW_PROTOCOL.md` | `.md` | 10,93 KB | 2026-12-18 13:33 |
| `.\docs\PLAN.md` | `.md` | 8,99 KB | 2026-12-20 14:03 |
| `.\docs\PROCESS_MINING_SPEC.md` | `.md` | 23,34 KB | 2026-12-18 14:28 |
| `.\docs\PROGRESS.md` | `.md` | 47,37 KB | 2026-12-20 14:27 |
| `.\docs\PROJECT_PASSPORT.md` | `.md` | 13,07 KB | 2026-12-18 14:27 |
| `.\docs\RACI.md` | `.md` | 10,65 KB | 2026-12-18 13:48 |
| `.\docs\ROI_MODEL.md` | `.md` | 11,26 KB | 2026-12-18 13:44 |
| `.\docs\SPEC.md` | `.md` | 29,79 KB | 2026-12-20 14:27 |
| `.\docs\TEST_SCENARIOS.md` | `.md` | 15,52 KB | 2026-12-20 14:02 |
| `.\docs\USE_CASES.md` | `.md` | 4,12 KB | 2026-12-14 14:29 |
| `.\docs\USER_STORIES.md` | `.md` | 6,62 KB | 2026-12-18 14:28 |
| `.\LICENSE` | `(без)` | 1,07 KB | 2026-12-18 14:47 |
| `.\opencode.json` | `.json` | 304 B | 2026-12-18 17:05 |
| `.\pyproject.toml` | `.toml` | 442 B | 2026-12-14 22:48 |
| `.\README.md` | `.md` | 12,84 KB | 2026-12-20 14:02 |
| `.\render.yaml` | `.yaml` | 1,14 KB | 2026-12-18 16:57 |
| `.\report.ps1` | `.ps1` | 8,43 KB | 2026-12-14 19:01 |
| `.\requirements.txt` | `.txt` | 190 B | 2026-12-14 22:48 |
| `.\scripts\generate_history.py` | `.py` | 5,13 KB | 2026-12-18 14:19 |
| `.\scripts\generate_manuals.py` | `.py` | 2,97 KB | 2026-12-18 14:19 |
| `.\scripts\init_db.py` | `.py` | 2,05 KB | 2026-12-14 23:29 |
| `.\scripts\simulate_dynamics.py` | `.py` | 2,17 KB | 2026-12-14 22:08 |
| `.\SECURITY.md` | `.md` | 3,91 KB | 2026-12-20 14:27 |
| `.\tests\__init__.py` | `.py` | 0 B | 2026-12-14 13:51 |
| `.\tests\conftest.py` | `.py` | 5,89 KB | 2026-12-20 14:29 |
| `.\tests\test_api.py` | `.py` | 13,16 KB | 2026-12-20 14:29 |
| `.\tests\test_db.py` | `.py` | 3,49 KB | 2026-12-20 14:29 |
| `.\tests\test_health.py` | `.py` | 1015 B | 2026-12-18 14:47 |
| `.\tests\test_integrity.py` | `.py` | 9,49 KB | 2026-12-20 14:29 |
| `.\tests\test_lifespan.py` | `.py` | 6,42 KB | 2026-12-20 14:26 |
| `.\tests\test_models.py` | `.py` | 7,06 KB | 2026-12-20 14:29 |
| `.\tests\test_monitoring.py` | `.py` | 13,85 KB | 2026-12-18 14:16 |
| `.\tests\test_process.py` | `.py` | 9,30 KB | 2026-12-18 14:17 |
| `.\tests\test_resilience.py` | `.py` | 2,19 KB | 2026-12-14 22:48 |
| `.\tests\test_retention.py` | `.py` | 3,34 KB | 2026-12-18 14:17 |
| `.\tests\test_security.py` | `.py` | 3,16 KB | 2026-12-20 14:26 |
| `.\tests\test_seed.py` | `.py` | 9,03 KB | 2026-12-20 14:03 |
| `.\tests\test_simulator.py` | `.py` | 8,35 KB | 2026-12-18 16:56 |
| `.\tests\test_web.py` | `.py` | 17,62 KB | 2026-12-20 14:21 |

---

Отчёт сгенерирован автоматически скриптом PowerShell 5.1.
