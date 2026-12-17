# Доверенная мультиагентная система ИИ для аудита рукописной промышленной документации

**Trustworthy Multi-Agent AI Framework for Automated Industrial Document Auditing Using Handwritten Text Recognition (HTR) and Retrieval-Augmented Generation (RAG)**

Авторы: Ленара Сымбаткызы, Айвар Сахипов (Astana IT University). Статья принята на конференцию SIDe'26.

*English summary:* research prototype. The HTR module (line segmentation + pretrained Cyrillic TrOCR) is implemented and
measured on 27 real handwritten fragments; the retrieval and compliance agents are an architecture proposal with an
evaluation protocol, not finished results. The recognition quality is improved but **not production-ready**.

## Что это

Горные предприятия до сих пор ведут геологические журналы, сменные отчёты и акты на бумаге. Обычные OCR-системы плохо читают
рукописный текст, а языковые модели без опоры на источники могут давать непроверяемые выводы о нарушениях.

Предложена архитектура из четырёх агентов:
1. **Понимание документа** — подготовка скана и распознавание рукописи (HTR).
2. **Поиск доказательств** — поиск подходящих норм и регламентов (RAG).
3. **Объяснимая проверка соответствия** — поиск отклонений.
4. **Оркестратор доверия** — оценка уверенности, привязка каждого вывода к фрагменту документа и найденной норме, передача спорных случаев человеку.

## Что реализовано, а что нет

| Компонент | Статус |
| --- | --- |
| Распознавание рукописи: нарезка на строки + TrOCR | реализовано и измерено (`htr_baseline/`, `src/line_pipeline.py`) |
| Построчное дообучение с проверкой по фрагментам | код готов (`src/colab_line_finetune.py`), **результаты ещё не получены** |
| Синтетические строки рукописными шрифтами | реализовано (`src/synthetic_augmentation.py`) |
| Правила-флаги риска по тексту (глубины, термины и др.) | реализовано (`src/risk_flags.py`), проверено только на небольшой выборке |
| Поиск норм (RAG), проверка соответствия, оркестратор | **только архитектура и протокол оценки** |

## Результаты распознавания (27 реальных фрагментов)

Ошибка символов (CER) и слов (WER); меньше — лучше. Значения **выше 1** возможны и означают, что в выводе больше ошибок, чем символов в эталоне.

| Вариант | CER | WER | Источник |
| --- | --- | --- | --- |
| Tesseract 5 (rus), как в статье | 1,48 | 3,69 | статья SIDe'26, Таблица II |
| TrOCR (предобученный) + нарезка на строки, как в статье | 0,81 | 1,28 | статья SIDe'26, Таблица II |
| TrOCR без дообучения, фрагмент целиком | 0,990 | 1,000 | `results/results_lineprobe.json` |
| TrOCR без дообучения, только колонка текста | 0,978 | 0,999 | `results/results_lineprobe.json` |
| TrOCR без дообучения, построчно, строки склеены | 0,723 | 1,196 | `results/results_lineprobe.json` |
| Tesseract (rus), другая подготовка, фрагмент целиком | 1,038 | — | `results/tesseract_baseline_results.json` |
| EasyOCR, фрагмент целиком | 1,512 | — | `results/easyocr_baseline_results.json` |

**Как читать эту таблицу.**
- Строки таблицы получены с разной подготовкой изображений, поэтому напрямую сравнивать их нельзя.
- В части фрагментов эталонные транскрипции не совпадают с картинками или покрывают текст не полностью (см. `dataset/DATA_NOTES.md`). Это завышает ошибки и исправляется.
- Главный вывод: подача модели по одной строке резко улучшает распознавание, но качество остаётся недостаточным для промышленного использования.

## TrustLog platform (course work): how to run

Current release: **v0.3.0** (see `CHANGELOG.md`). Task board: https://github.com/users/LenarasCode/projects/1

### Option A: everything in Docker (PostgreSQL, Redis, web panel, worker)
Requirements: Docker with Compose v2.
```
cp .env.example .env            # then change every value in .env
docker compose up -d --build --wait
docker compose exec web python -m trustlog add-user clerk1 clerk <password>
docker compose exec web python -m trustlog add-user rev1 reviewer <password>
# open http://127.0.0.1:8000 ; upload dataset/images/crop12.jpg as clerk1, review as rev1 (Review queue)
docker compose exec web python -m trustlog verify-audit
docker compose down             # add -v to delete the data
```

### Option B: Python only (SQLite, no queue), for development and the tests
Requirements: Python 3.11+.
```
pip install -r requirements-app.txt
python -m pytest -q                         # 38 tests (1 needs a Redis broker, skipped otherwise)
python -m trustlog add-user clerk1 clerk <password>
python -m trustlog serve                    # http://127.0.0.1:5000
python -m trustlog process dataset/images/crop12.jpg && python -m trustlog verify-audit
```

### Configuration (environment variables)
| Variable | Default | Meaning |
| --- | --- | --- |
| TRUSTLOG_DATABASE_URL | sqlite:///var/trustlog.db | SQLAlchemy URL (PostgreSQL: `postgresql+psycopg://...`) |
| TRUSTLOG_JOB_RUNNER | inline | `inline` or `celery` |
| TRUSTLOG_BROKER_URL | redis://localhost:6379/0 | Celery broker |
| TRUSTLOG_RECOGNIZER | oracle | `oracle` (reference text, demo), `stub`, `trocr` (needs requirements-model.txt) |
| TRUSTLOG_CONFIDENCE_THRESHOLD | 1.0 | tau; 1.0 sends every line to a person (PoC-1) |
| TRUSTLOG_CALIBRATION_FILE | results/calibration.json | Platt parameters (model-specific) |
| TRUSTLOG_TROCR_INT8 / TRUSTLOG_TROCR_MAX_NEW_TOKENS | 0 / 40 | CPU speed options |
| TRUSTLOG_SECRET_KEY | dev value | session key; set it in production |

### Tests against PostgreSQL and Redis
`TRUSTLOG_TEST_DATABASE_URL=postgresql+psycopg://user:pw@host/db TRUSTLOG_TEST_BROKER_URL=redis://host:6379/0 python -m pytest -q`

### CI
`.github/workflows/ci.yml` on every push to main, every pull request and every `v*` tag:
lint (ruff incl. security rules) → tests on SQLite and on PostgreSQL + Redis (JUnit artifacts) →
workflow smoke test and Docker stack test (build, start, upload through the API, worker, audit check).

### Assignment 4: tests and evaluation (reproduce)

```bash
pytest -q --junitxml=results/junit-sqlite.xml                       # 63 tests (1 needs a broker)
python tools/junit_to_matrix.py results/junit-sqlite.xml            # -> docs/a4/test_matrix.csv
python poc/rules_on_reference.py                                    # E-1 rules on reference text
python poc/rules_on_ocr.py                                          # E-2 rules on TrOCR output, gating cost
python poc/baseline_tesseract.py && python poc/compare_bootstrap.py # E-3 Tesseract baseline, bootstrap CI
TRUSTLOG_RECOGNIZER=replay python -m trustlog serve                 # pilot set-up without the model
```

Results and records: `docs/a4/` (evaluation, security, issue log, efficiency, pilot kit).

### Course documents in the repository
| What | Where |
| --- | --- |
| PoC-1 protocol, script, results | `poc/README.md`, `poc/poc_confidence.py`, `results/poc_*` |
| Calibration, rule run on reference text, speed benchmark | `poc/calibrate.py`, `poc/rules_on_reference.py`, `poc/bench_speed.py`, `results/` |
| ADRs, evaluation protocol | `docs/adr/`, `docs/a2/evaluation_protocol.md` |
| Code review | `docs/a3/code_review.md` |
| Backlog, tests, traceability, risks | `project-management/*.csv` |
| AI use log | `docs/ai-log.md` |

## Структура репозитория

```
practice_app/                       исходное приложение практики (локальный сайт PDF → текст → Excel, Tesseract)
demo/demo_trocr_lines.py             демо: фрагмент → строки → TrOCR, рядом эталон
dataset/images/                      27 фрагментов рукописного журнала (cropXX.jpg), использованы в статье
dataset/ground_truth.json            транскрипции 27 фрагментов
dataset/DATA_NOTES.md                происхождение данных и известные проблемы транскрипций
htr_baseline/run_htr_comparison.py   скрипт оценки из статьи (Tesseract и TrOCR)
src/line_pipeline.py                 обрезка колонки по линейке и нарезка на строки
src/line_labels.py                   построчная разметка (105 строк)
src/colab_line_finetune.py           построчное дообучение, проверка по фрагментам (Google Colab, GPU)
src/synthetic_augmentation.py        аугментации и синтетические строки
src/geo_dictionary.py                словарь геологических терминов
src/risk_flags.py                    правила-флаги риска
notebooks/GeoHTR_RF_line_probe.ipynb замер «целиком / колонка / построчно» без обучения
results/                             сохранённые результаты запусков
fonts/                               рукописные шрифты Marck Script и Neucha (лицензия SIL OFL)
```

## Данные

В `dataset/images/` лежат 27 фрагментов (колонка текста геологического журнала скважины, интервал 254–550 м), на которых
получены результаты статьи. Адреса и названия предприятия из фрагментов вырезаны. Полная страница и остальные страницы
журнала в репозиторий не входят. Подробности и известные проблемы транскрипций: `dataset/DATA_NOTES.md`.

## Демо

1. Исходное приложение практики (локальный сайт): см. `practice_app/README_ЗАПУСК.md`, запуск `python web_app.py`, адрес http://127.0.0.1:5000.
2. Наш подход на одном фрагменте: `python demo/demo_trocr_lines.py dataset/images/crop21.jpg` (нужны `pip install -r requirements.txt`; модель скачивается при первом запуске, ~1,4 ГБ).

## Как воспроизвести

```
pip install -r requirements.txt
python htr_baseline/run_htr_comparison.py
```

Скрипт читает `dataset/images/` и `dataset/ground_truth.json` и сохраняет `results.json` рядом с собой.
Для Tesseract нужна установленная программа Tesseract OCR с русским языковым пакетом.

Построчное дообучение запускается в Google Colab с GPU (T4). Создайте на Google Drive папку `GeoHTR` и положите в неё
папки `dataset` и `fonts` из репозитория и файлы `src/geo_dictionary.py`, `src/synthetic_augmentation.py`.
Затем скопируйте `src/colab_line_finetune.py` в одну ячейку Colab и запустите.
