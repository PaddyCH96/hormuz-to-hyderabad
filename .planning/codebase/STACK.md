---
focus: tech
date: 2026-07-08
---

# Technology Stack: Hormuz-to-Hyderabad

## Languages & Runtime

- **Python 3.12+** — sole language; no TypeScript, JS, or other runtimes
- **Streamlit 1.55.0** — web UI framework (server-rendered, single-threaded)

## Core Dependencies (8 packages)

| Package | Version | Purpose | Used In |
|---------|---------|---------|---------|
| `streamlit` | 1.55.0 | Dashboard UI framework | `app/app.py`, all pages/components |
| `pandas` | 2.3.3 | Data processing, CSV I/O | `app/repositories/`, `app/services/` |
| `plotly` | 6.6.0 | Interactive charts | `app/components/charts.py`, heatmap |
| `fredapi` | 0.5.2 | FRED economic data API | `app/services/collection_service.py` |
| `yfinance` | 1.2.0 | Yahoo Finance market data | `app/services/collection_service.py` |
| `requests` | 2.32.5 | HTTP requests (NSE, RSS) | `app/services/collection_service.py` |
| `feedparser` | 6.0.12 | RSS news feed parsing | `app/services/collection_service.py` |
| `python-dotenv` | 1.2.2 | Environment variable loading | `config/settings.py` |

## Quality Tooling

| Tool | Purpose | Config |
|------|---------|--------|
| `pytest` | Test runner | `pyproject.toml` |
| `coverage` | Code coverage measurement | `pyproject.toml` (threshold 85%) |
| `ruff` | Linter (replaces flake8/isort) | `pyproject.toml` (line-length 120) |
| `mypy` | Type checker | `pyproject.toml` |
| `pytest-cov` | Coverage plugin for pytest | `pyproject.toml` |

## Python Project Configuration (`pyproject.toml`)

- Single-source project (no monorepo)
- pytest configured with `python_files = tests/**/test_*.py`
- coverage target: 85% overall, per-file thresholds via `.coveragerc`
- ruff: 0-error enforced, line-length 120, per-file `E501` ignores for generated/model files
- mypy: strict mode for source files, test files excluded

## No External Infrastructure

- **No database**: all storage is CSV files in `data/`
- **No cache layer**: Streamlit `@st.cache_data(ttl=300)` for in-memory caching
- **No message queue**: all operations are synchronous
- **No containerization**: runs directly via `streamlit run`
- **No CI/CD**: suite is CI-ready but not automated
- **No cloud deployment**: local-only

## Environment Requirements (`.env`)

- `FRED_API_KEY` — required for data collection; validated at startup
- All other data sources (Yahoo Finance, NSE, RSS) are public/unauthenticated
- `.env` is gitignored; `.env.example` tracks the expected format
