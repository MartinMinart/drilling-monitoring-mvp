# Структура папки: drilling-monitoring-mvp

**Полный путь:** ``C:\Users\MI\Desktop\drilling-monitoring-mvp``

**Дата отчёта:** 2026-12-14 16:48:22

**Исключённые паттерны:** ``\.venv|\.git\\|\.git$|__pycache__|\.pytest_cache|\.ruff_cache|\.github\\modernize|\.pyc$``

---

## Общая сводка

| Показатель | Значение |
|---|---|
| Всего файлов | 70 |
| Общий размер | 130,56 KB |
| Папок верхнего уровня | 6 |
| Файлов в корне | 10 |

---

## Разбивка по форматам

| Формат | Файлов | Размер | % от объёма |
|---|---:|---:|---:|
| `.md` | 17 | 95,84 KB | 73,4% |
| `.py` | 36 | 18,08 KB | 13,8% |
| `.ps1` | 1 | 8,33 KB | 6,4% |
| `.json` | 4 | 3,14 KB | 2,4% |
| `.html` | 4 | 1,53 KB | 1,2% |
| `.css` | 1 | 1,12 KB | 0,9% |
| `.example` | 1 | 609 B | 0,5% |
| `.yaml` | 1 | 595 B | 0,4% |
| `.yml` | 1 | 538 B | 0,4% |
| `(без)` | 1 | 308 B | 0,2% |
| `.gitignore` | 1 | 256 B | 0,2% |
| `.txt` | 1 | 207 B | 0,2% |
| `.dockerignore` | 1 | 80 B | 0,1% |

---

## Топ-10 крупнейших файлов

| # | Размер | Файл |
|---:|---:|---|
| 1 | 14,83 KB | `.\docs\BRD.md` |
| 2 | 10,88 KB | `.\docs\INTERVIEW_PROTOCOL.md` |
| 3 | 9,26 KB | `.\docs\CHEATSHEET_THEORY.md` |
| 4 | 8,33 KB | `.\report.ps1` |
| 5 | 7,90 KB | `.\docs\GLOSSARY.md` |
| 6 | 7,22 KB | `.\docs\DIAGRAMS.md` |
| 7 | 6,68 KB | `.\docs\SPEC.md` |
| 8 | 6,56 KB | `.\docs\USER_STORIES.md` |
| 9 | 4,96 KB | `.\docs\DECISIONS.md` |
| 10 | 4,41 KB | `.\docs\CONTEXT.md` |

---

## Разбивка по папкам верхнего уровня

| Папка | Файлов | Размер |
|---|---:|---:|
| `.github` | 1 | 538 B |
| `app` | 32 | 15,91 KB |
| `data` | 3 | 2,99 KB |
| `docs` | 15 | 90,84 KB |
| `scripts` | 2 | 638 B |
| `tests` | 7 | 4,19 KB |
| `(файлы в корне)` | 10 | 15,48 KB |

---

## Дерево файлов

```text
├── [.github]
│   └── [workflows]
│       └── ci.yml  —  538 B  [.yml]
├── [app]
│   ├── [api]
│   │   ├── __init__.py  —  0 B  [.py]
│   │   ├── demo.py  —  0 B  [.py]
│   │   ├── deps.py  —  0 B  [.py]
│   │   ├── equipment.py  —  0 B  [.py]
│   │   ├── measurements.py  —  0 B  [.py]
│   │   ├── status.py  —  0 B  [.py]
│   │   └── tasks.py  —  0 B  [.py]
│   ├── [models]
│   │   ├── __init__.py  —  372 B  [.py]
│   │   ├── equipment.py  —  2,30 KB  [.py]
│   │   ├── measurement.py  —  1,49 KB  [.py]
│   │   ├── regulation.py  —  1,43 KB  [.py]
│   │   ├── task.py  —  1,91 KB  [.py]
│   │   └── user.py  —  0 B  [.py]
│   ├── [schemas]
│   │   ├── __init__.py  —  0 B  [.py]
│   │   ├── equipment.py  —  0 B  [.py]
│   │   ├── measurement.py  —  0 B  [.py]
│   │   └── task.py  —  0 B  [.py]
│   ├── [services]
│   │   ├── __init__.py  —  0 B  [.py]
│   │   ├── monitoring.py  —  0 B  [.py]
│   │   ├── seed.py  —  1,46 KB  [.py]
│   │   └── simulator.py  —  0 B  [.py]
│   ├── [static]
│   │   ├── [manuals]
│   │   └── style.css  —  1,12 KB  [.css]
│   ├── [templates]
│   │   ├── base.html  —  902 B  [.html]
│   │   ├── dashboard.html  —  0 B  [.html]
│   │   ├── equipment.html  —  0 B  [.html]
│   │   └── placeholder.html  —  662 B  [.html]
│   ├── [web]
│   │   ├── __init__.py  —  0 B  [.py]
│   │   └── dashboard.py  —  0 B  [.py]
│   ├── __init__.py  —  75 B  [.py]
│   ├── config.py  —  841 B  [.py]
│   ├── database.py  —  1,09 KB  [.py]
│   └── main.py  —  2,34 KB  [.py]
├── [data]
│   └── [synthetic]
│       ├── equipment.json  —  919 B  [.json]
│       ├── measurements_scenario.json  —  878 B  [.json]
│       └── regulations.json  —  1,23 KB  [.json]
├── [docs]
│   ├── API.md  —  3,04 KB  [.md]
│   ├── BRD.md  —  14,83 KB  [.md]
│   ├── CHEATSHEET_THEORY.md  —  9,26 KB  [.md]
│   ├── CODE_TOUR.md  —  2,96 KB  [.md]
│   ├── CONTEXT.md  —  4,41 KB  [.md]
│   ├── DECISIONS.md  —  4,96 KB  [.md]
│   ├── DIAGRAMS.md  —  7,22 KB  [.md]
│   ├── GLOSSARY.md  —  7,90 KB  [.md]
│   ├── INTERVIEW_PROTOCOL.md  —  10,88 KB  [.md]
│   ├── PLAN.md  —  2,97 KB  [.md]
│   ├── PROGRESS.md  —  1,26 KB  [.md]
│   ├── SPEC.md  —  6,68 KB  [.md]
│   ├── TEST_SCENARIOS.md  —  3,80 KB  [.md]
│   ├── USE_CASES.md  —  4,12 KB  [.md]
│   └── USER_STORIES.md  —  6,56 KB  [.md]
├── [scripts]
│   ├── init_db.py  —  638 B  [.py]
│   └── simulate_dynamics.py  —  0 B  [.py]
├── [tests]
│   ├── __init__.py  —  0 B  [.py]
│   ├── conftest.py  —  0 B  [.py]
│   ├── test_api.py  —  0 B  [.py]
│   ├── test_health.py  —  799 B  [.py]
│   ├── test_models.py  —  3,41 KB  [.py]
│   ├── test_monitoring.py  —  0 B  [.py]
│   └── test_simulator.py  —  0 B  [.py]
├── .dockerignore  —  80 B  [.dockerignore]
├── .env.example  —  609 B  [.example]
├── .gitignore  —  256 B  [.gitignore]
├── .markdownlint.json  —  156 B  [.json]
├── AGENTS.md  —  3,26 KB  [.md]
├── Dockerfile  —  308 B  [(без)]
├── README.md  —  1,73 KB  [.md]
├── render.yaml  —  595 B  [.yaml]
├── report.ps1  —  8,33 KB  [.ps1]
└── requirements.txt  —  207 B  [.txt]
```

---

## Полный список файлов

| Файл | Формат | Размер | Изменён |
|---|---|---:|---|
| `.\.dockerignore` | `.dockerignore` | 80 B | 2026-12-14 13:51 |
| `.\.env.example` | `.example` | 609 B | 2026-12-14 13:51 |
| `.\.github\workflows\ci.yml` | `.yml` | 538 B | 2026-12-14 13:54 |
| `.\.gitignore` | `.gitignore` | 256 B | 2026-12-14 15:42 |
| `.\.markdownlint.json` | `.json` | 156 B | 2026-12-14 15:41 |
| `.\AGENTS.md` | `.md` | 3,26 KB | 2026-12-14 13:54 |
| `.\app\__init__.py` | `.py` | 75 B | 2026-12-14 13:51 |
| `.\app\api\__init__.py` | `.py` | 0 B | 2026-12-14 13:48 |
| `.\app\api\demo.py` | `.py` | 0 B | 2026-12-14 13:48 |
| `.\app\api\deps.py` | `.py` | 0 B | 2026-12-14 13:48 |
| `.\app\api\equipment.py` | `.py` | 0 B | 2026-12-14 13:48 |
| `.\app\api\measurements.py` | `.py` | 0 B | 2026-12-14 13:48 |
| `.\app\api\status.py` | `.py` | 0 B | 2026-12-14 13:48 |
| `.\app\api\tasks.py` | `.py` | 0 B | 2026-12-14 13:48 |
| `.\app\config.py` | `.py` | 841 B | 2026-12-14 13:52 |
| `.\app\database.py` | `.py` | 1,09 KB | 2026-12-14 16:09 |
| `.\app\main.py` | `.py` | 2,34 KB | 2026-12-14 16:16 |
| `.\app\models\__init__.py` | `.py` | 372 B | 2026-12-14 16:09 |
| `.\app\models\equipment.py` | `.py` | 2,30 KB | 2026-12-14 16:09 |
| `.\app\models\measurement.py` | `.py` | 1,49 KB | 2026-12-14 16:10 |
| `.\app\models\regulation.py` | `.py` | 1,43 KB | 2026-12-14 16:09 |
| `.\app\models\task.py` | `.py` | 1,91 KB | 2026-12-14 16:10 |
| `.\app\models\user.py` | `.py` | 0 B | 2026-12-14 13:48 |
| `.\app\schemas\__init__.py` | `.py` | 0 B | 2026-12-14 13:48 |
| `.\app\schemas\equipment.py` | `.py` | 0 B | 2026-12-14 13:48 |
| `.\app\schemas\measurement.py` | `.py` | 0 B | 2026-12-14 13:48 |
| `.\app\schemas\task.py` | `.py` | 0 B | 2026-12-14 13:48 |
| `.\app\services\__init__.py` | `.py` | 0 B | 2026-12-14 13:48 |
| `.\app\services\monitoring.py` | `.py` | 0 B | 2026-12-14 13:48 |
| `.\app\services\seed.py` | `.py` | 1,46 KB | 2026-12-14 16:11 |
| `.\app\services\simulator.py` | `.py` | 0 B | 2026-12-14 13:48 |
| `.\app\static\style.css` | `.css` | 1,12 KB | 2026-12-14 13:52 |
| `.\app\templates\base.html` | `.html` | 902 B | 2026-12-14 15:33 |
| `.\app\templates\dashboard.html` | `.html` | 0 B | 2026-12-14 13:48 |
| `.\app\templates\equipment.html` | `.html` | 0 B | 2026-12-14 13:48 |
| `.\app\templates\placeholder.html` | `.html` | 662 B | 2026-12-14 13:52 |
| `.\app\web\__init__.py` | `.py` | 0 B | 2026-12-14 13:48 |
| `.\app\web\dashboard.py` | `.py` | 0 B | 2026-12-14 13:48 |
| `.\data\synthetic\equipment.json` | `.json` | 919 B | 2026-12-14 16:12 |
| `.\data\synthetic\measurements_scenario.json` | `.json` | 878 B | 2026-12-14 16:13 |
| `.\data\synthetic\regulations.json` | `.json` | 1,23 KB | 2026-12-14 16:13 |
| `.\Dockerfile` | `(без)` | 308 B | 2026-12-14 13:54 |
| `.\docs\API.md` | `.md` | 3,04 KB | 2026-12-14 14:33 |
| `.\docs\BRD.md` | `.md` | 14,83 KB | 2026-12-14 14:28 |
| `.\docs\CHEATSHEET_THEORY.md` | `.md` | 9,26 KB | 2026-12-14 15:44 |
| `.\docs\CODE_TOUR.md` | `.md` | 2,96 KB | 2026-12-14 15:28 |
| `.\docs\CONTEXT.md` | `.md` | 4,41 KB | 2026-12-14 14:27 |
| `.\docs\DECISIONS.md` | `.md` | 4,96 KB | 2026-12-14 15:13 |
| `.\docs\DIAGRAMS.md` | `.md` | 7,22 KB | 2026-12-14 15:28 |
| `.\docs\GLOSSARY.md` | `.md` | 7,90 KB | 2026-12-14 15:44 |
| `.\docs\INTERVIEW_PROTOCOL.md` | `.md` | 10,88 KB | 2026-12-14 15:29 |
| `.\docs\PLAN.md` | `.md` | 2,97 KB | 2026-12-14 15:14 |
| `.\docs\PROGRESS.md` | `.md` | 1,26 KB | 2026-12-14 15:11 |
| `.\docs\SPEC.md` | `.md` | 6,68 KB | 2026-12-14 15:30 |
| `.\docs\TEST_SCENARIOS.md` | `.md` | 3,80 KB | 2026-12-14 14:29 |
| `.\docs\USE_CASES.md` | `.md` | 4,12 KB | 2026-12-14 14:29 |
| `.\docs\USER_STORIES.md` | `.md` | 6,56 KB | 2026-12-14 14:29 |
| `.\README.md` | `.md` | 1,73 KB | 2026-12-14 15:32 |
| `.\render.yaml` | `.yaml` | 595 B | 2026-12-14 13:54 |
| `.\report.ps1` | `.ps1` | 8,33 KB | 2026-12-14 16:48 |
| `.\requirements.txt` | `.txt` | 207 B | 2026-12-14 14:18 |
| `.\scripts\init_db.py` | `.py` | 638 B | 2026-12-14 16:15 |
| `.\scripts\simulate_dynamics.py` | `.py` | 0 B | 2026-12-14 13:48 |
| `.\tests\__init__.py` | `.py` | 0 B | 2026-12-14 13:51 |
| `.\tests\conftest.py` | `.py` | 0 B | 2026-12-14 13:48 |
| `.\tests\test_api.py` | `.py` | 0 B | 2026-12-14 13:48 |
| `.\tests\test_health.py` | `.py` | 799 B | 2026-12-14 13:53 |
| `.\tests\test_models.py` | `.py` | 3,41 KB | 2026-12-14 16:17 |
| `.\tests\test_monitoring.py` | `.py` | 0 B | 2026-12-14 13:48 |
| `.\tests\test_simulator.py` | `.py` | 0 B | 2026-12-14 13:48 |

---

Отчёт сгенерирован автоматически скриптом PowerShell 5.1.
