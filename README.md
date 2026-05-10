# EU Vacancy Pipeline

A personal pipeline that reads European Commission vacancy notice PDFs, evaluates each one against your CV using an LLM, and produces an interactive dashboard so you can browse, filter, and prioritise applications.

![dashboard screenshot placeholder](docs/dashboard.png)

---

## Features

- **PDF extraction** — converts EC vacancy PDFs to clean text via `pdftotext`
- **Structured parsing** — extracts COM number, title, unit, grade, location, dates, budget, contact from each notice
- **LLM evaluation** — scores each vacancy (0–100) against your CV with decision, strengths, gaps, and missing keywords
- **Result caching** — re-runs are free: already-evaluated vacancies are served from a local cache keyed on `(com_number, cv_hash)`
- **Interactive dashboard** — single-file HTML with filtering by decision, status, location, and budget; modal detail view per vacancy
- **Customisable prompt** — the evaluation rubric lives in `prompts/fit_evaluator_v1.txt`, not hardcoded

---

## Prerequisites

| Tool | Version | Install |
|------|---------|---------|
| Python | 3.10+ | [python.org](https://www.python.org) |
| pdftotext | any | `brew install poppler` (macOS) / `apt install poppler-utils` |
| OpenAI API key | — | [platform.openai.com](https://platform.openai.com) |

---

## Quick start

```bash
# 1. Clone
git clone https://github.com/<you>/eu-vacancy-pipeline.git
cd eu-vacancy-pipeline

# 2. Configure
cp .env.example .env
# edit .env and set OPENAI_API_KEY=sk-...

# 3. Add your CV
cp data/cv.example.txt data/cv.txt
# edit data/cv.txt with your actual CV (plain text / markdown)

# 4. Drop vacancy PDFs into notices/
cp ~/Downloads/vacancyNotice.*.pdf notices/

# 5. Run
make setup   # create venv, install deps
make run     # extract → evaluate → generate dashboard → open in browser
```

On subsequent runs, `make run` re-evaluates only new or changed vacancies; the rest are served from cache.

---

## Make targets

| Target | What it does |
|--------|-------------|
| `make setup` | Create `.venv`, install dependencies and the `vacancy-pipeline` package |
| `make import` | Copy PDFs from `~/Download/vacancyNoti.*.pdf` to `notices/` |
| `make run` | Full pipeline (extract → evaluate → dashboard) then open in browser |
| `make rerun` | Wipe all results and re-evaluate from scratch |
| `make pipeline` | Run pipeline only (no browser open) |
| `make generate` | Regenerate `dashboard.html` from an existing `vacancies.json` |
| `make test` | Run the test suite |
| `make view` | Open `dashboard.html` in the default browser |
| `make clean` | Delete `vacancies.json`, `output/cache.json`, extracted texts |

---

## Configuration

All settings are read from environment variables or a `.env` file in the project root.

| Variable | Default | Description |
|----------|---------|-------------|
| `OPENAI_API_KEY` | — | **Required.** Your OpenAI API key |
| `OPENAI_MODEL` | `gpt-4o-mini` | Model used for evaluation |
| `MAX_RETRIES` | `3` | Retry attempts on API failure |
| `LOG_LEVEL` | `INFO` | Python logging level |

---

## Customising the evaluation prompt

The prompt used to score each vacancy lives in `prompts/fit_evaluator_v1.txt`. Edit it freely — the pipeline loads it at runtime and falls back to a built-in default if the file is missing.

The prompt includes a scoring rubric, decision thresholds, and EU-specific checks (language requirements, management flag, grade range). See the file for details.

To version a new prompt, create `prompts/fit_evaluator_v2.txt` and update `cli.py` to point to it, then run `make rerun` to re-evaluate everything.

---

## Project layout

```
.
├── data/
│   ├── cv.txt                   # Your CV (gitignored — add your own)
│   ├── cv.example.txt           # Template showing expected format
│   └── vacancies/               # Extracted PDF text (gitignored, generated)
├── notices/                     # Input PDFs (gitignored — add your own)
├── output/
│   └── cache.json               # Evaluation cache (gitignored, generated)
├── prompts/
│   └── fit_evaluator_v1.txt     # LLM scoring rubric — edit this
├── tests/
│   └── test_regex_parser.py     # Unit tests for the parser
├── vacancy_parser/              # Installable Python package
│   └── vacancy_pipeline/
│       ├── domain/models.py     # Vacancy + FitResult data models
│       ├── ports/               # Abstract interfaces (Hexagonal Architecture)
│       ├── adapters/            # Concrete implementations
│       │   ├── pdf_extractor.py
│       │   ├── regex_parser.py
│       │   └── openai_evaluator.py
│       ├── reporters/
│       │   └── html.py          # Dashboard generator
│       ├── services/
│       │   ├── pipeline.py      # Orchestration
│       │   └── cache.py         # Result cache
│       ├── settings.py          # pydantic-settings config
│       └── cli.py               # Entry point
├── .env.example
├── Makefile
├── requirements.txt
└── LICENSE
```

---

## How it works

```
notices/*.pdf
    │
    ▼  PdfExtractor  (pdftotext + text cleaning)
raw text
    │
    ▼  RegexParser   (COM number, title, unit, grade, dates, …)
Vacancy objects
    │
    ├─ expired? ──► SKIPPED_EXPIRED
    ├─ cached?  ──► cached FitResult
    │
    ▼  OpenAIEvaluator  (prompt + CV + job text)
FitResult  { decision, score, strengths, gaps, keywords, reasoning }
    │
    ▼  vacancies.json  +  dashboard.html
```

The architecture follows the **Ports & Adapters** (Hexagonal) pattern: domain models and port interfaces are decoupled from concrete I/O adapters, so any component (extractor, parser, evaluator, reporter) can be swapped independently.

---

## Adapting for other job boards

The regex parser targets the EC vacancy notice format. To support a different source:

1. Subclass `TextExtractor` in `adapters/` if the source is not a PDF
2. Subclass `VacancyParser` with patterns for the new format
3. Wire the new adapter in `cli.py`

---

## Contributing

Issues and PRs are welcome. The main areas where contributions add value:

- **Parser improvements** — the regex patterns occasionally miss fields in edge-case PDF layouts
- **New evaluator adapters** — e.g. a local-model evaluator that runs without an API key
- **Tests** — coverage for the pipeline service and evaluator retry logic

---

## License

MIT — see [LICENSE](LICENSE).
