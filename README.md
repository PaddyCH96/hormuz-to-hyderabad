# Hormuz-to-Hyderabad

[![Python](https://img.shields.io/badge/Python-3.12%2B-blue)](https://python.org)
[![Tests](https://img.shields.io/badge/tests-418%20passing-brightgreen)](tests/)
[![Lint](https://img.shields.io/badge/ruff-0%20errors-brightgreen)](https://docs.astral.sh/ruff/)
[![Type Check](https://img.shields.io/badge/mypy-0%20errors-brightgreen)](https://mypy-lang.org/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

**Hormuz-to-Hyderabad** is an AI-powered geopolitical and macroeconomic intelligence platform that analyzes how global events — such as disruptions in the Strait of Hormuz — propagate through the Indian economy and impact industries, businesses, and financial markets.

Rather than simply visualizing historical data, the platform combines real-time market data, macroeconomic indicators, deterministic analytics, sector intelligence, scenario simulation, and a **conversational AI analyst** to help users understand **what is happening, why it is happening, and what could happen next**.

The system continuously ingests data from multiple public sources, including Brent crude prices, USD/INR exchange rates, inflation data, foreign institutional investment (FII) flows, and global news feeds. It processes this information through a modular analytics engine to generate executive summaries, economic risk assessments, sector-level impact analysis, forward-looking scenario simulations, and natural language explanations via an embedded RAG chatbot.

---

## Architecture

```
User (Browser)
     │
     ▼
┌─────────────────────────────────────────────────────────────┐
│  Streamlit Dashboard  (app/app.py)                        │
│  ┌─────────────┐  ┌─────────────────────────────────┐     │
│  │ Pages       │  │  Components                     │     │
│  │  • Crisis Overview (Phase 3)                 │     │
│  │  • Oil Price Shock                            │     │
│  │  • India Macro Scorecard                      │     │
│  │  • Sector Heatmap (Phase 5)                   │     │
│  │  • Scenario Simulator (Phase 6)               │     │
│  └─────────────┘  │  • Charts, Metrics, Risk, etc.  │     │
│                  │  • Ask the Analyst 💬 (Phase 7) │     │
│                  └─────────────────────────────────┘     │
└───────────────────┬─────────────────────────────────────────┘
                    │
                    ▼
┌─────────────────────────────────────────────────────────────┐
│  Service Layer  (app/services/)                             │
│  • MarketService        — Market data queries               │
│  • AnalysisService      — Oil analysis                    │
│  • AnalyticsService     — Risk scoring, trends, insights  │
│  • SectorImpactEngine   — 18-sector scoring                 │
│  • EconomicIntelligence — Sector heatmap                    │
│  • ScenarioEngine       — Simulation / forecast             │
│  • CollectionService    — External API fetch              │
│  • RagService           — LLM query + FAQ fallback          │
│  • KnowledgeBase      — ChromaDB semantic search          │
└───────────────────┬─────────────────────────────────────────┘
                    │
                    ▼
┌─────────────────────────────────────────────────────────────┐
│  Repository Layer (app/repositories)                        │
│  • CsvRepository  (CSV → DataFrame)                       │
└───────────────────┬─────────────────────────────────────────┘
                    │
                    ▼
┌─────────────────────────────────────────────────────────────┐
│  Data Sources                                               │
│  FRED (Brent, CPI)  │  yfinance (USD/INR)                  │
│  NSE  (FII flows)   │  RSS (news)                          │
└─────────────────────────────────────────────────────────────┘
```

### Design Principles

- **Separation of Concerns**: UI (pages/components), business logic (services), data access (repositories), and configuration (config) are independent layers.
- **Repository Pattern**: The UI never reads CSV files directly. The repository layer abstracts data access.
- **Graceful Degradation**: Every external dependency and data source is protected. Missing data produces warnings, not crashes.
- **Deterministic Analytics**: All scoring, classification, and forecasting is deterministic — same inputs always produce same outputs.
- **Configuration Centralization**: All constants, paths, and source definitions live in the `config/` package.

---

## Features

| Feature | Description | Phase |
|---------|-------------|-------|
| **Crisis Overview** | Executive dashboard with risk gauge, key indicators, timeline, and insights | Phase 3 |
| **Oil Price Shock** | War impact analysis on Brent crude | Phase 2 |
| **India Macro Scorecard** | INR, CPI, FII macro trends | Phase 2 |
| **Sector Heatmap** | 18-sector impact scoring with grid/table/drill-down | Phase 5 |
| **Scenario Simulator** | What-if modeling with 6 built-in scenarios, 4-horizon forecasts, impact propagation, and data-driven recommendations | Phase 6 |
| **Ask the Analyst** | Natural language chat panel with hybrid LLM (Ollama → OpenAI/Anthropic) and FAQ fallback | Phase 7 |
| **Data Quality Monitoring** | Freshness tracking with stale data warnings and confidence scoring | Phase 3 |

---

## Tech Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| Dashboard | Streamlit | Interactive web UI |
| Charts | Plotly | Interactive visualizations |
| Data Processing | pandas | Data manipulation |
| External APIs | fredapi, yfinance, requests, feedparser | Market data, news |
| Vector DB | ChromaDB + sentence-transformers | RAG knowledge base |
| LLM Integration | Ollama, OpenAI, Anthropic | Conversational analyst |
| Testing | pytest, coverage, ruff, mypy | Quality pipeline |

---

## Quick Start

```bash
# 1. Clone the repository
git clone https://github.com/PaddyCH96/hormuz-to-hyderabad.git
cd hormuz-to-hyderabad

# 2. Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment
cp .env.example .env
# Edit .env and add your FRED_API_KEY (free at fred.stlouisfed.org)

# 5. Collect data
python scripts/collect_data.py

# 6. Launch dashboard
streamlit run app/app.py
```

Navigate to `http://localhost:8501`. Five dashboard pages + the **Ask the Analyst** sidebar are available.

### Optional: Enable AI Analyst

To use the conversational analyst with a local LLM:

```bash
# Install Ollama (https://ollama.com)
ollama pull llama3
ollama serve
```

Or add a cloud API key to `.env`:
```bash
CLOUD_API_KEY=sk-...
CLOUD_API_PROVIDER=openai  # or "anthropic"
```

---

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `FRED_API_KEY` | Yes | Federal Reserve Economic Data API key |
| `OLLAMA_ENDPOINT` | No | Local Ollama URL (default: `http://localhost:11434`) |
| `OLLAMA_MODEL` | No | Model name (default: `llama3`) |
| `CLOUD_API_KEY` | No | OpenAI or Anthropic API key |
| `CLOUD_API_PROVIDER` | No | `openai` or `anthropic` |

---

## Testing

```bash
# Run full test suite
python -m pytest tests/

# With coverage
coverage run -m pytest tests/
coverage report

# Static analysis
ruff check app/ config/ utils/ tests/
mypy app/
```

**418 tests** pass with 90% non-page code coverage. Full quality pipeline: ruff 0 errors, mypy 0 errors.

---

## Project Structure

```
hormuz-to-hyderabad/
├── app/                          # Streamlit application
│   ├── app.py                    # Entry point, navigation
│   ├── pages/                    # 5 dashboard page modules
│   ├── components/               # 8 reusable UI components
│   ├── services/                 # 9 business logic services
│   ├── repositories/             # CSV-backed data access
│   └── models/                   # 30 typed data models
├── scripts/                      # CLI entry points
│   ├── collect_data.py
│   └── analyze_oil.py
├── config/                       # Centralized configuration
│   ├── settings.py               # Environment validation
│   ├── constants.py              # Constants
│   ├── paths.py                  # File paths
│   └── sources.py                # API endpoints
├── utils/                        # Shared utilities
│   ├── logging.py                # Structured logging
│   └── validation.py             # Data validation
├── tests/                        # 418 tests, 20 test files
│   ├── unit/                     # Unit tests
│   ├── integration/              # Integration tests
│   └── regression/               # Regression tests
├── fixtures/                     # Test fixture CSVs
├── data/                         # CSV datasets (generated)
├── docs/                         # Documentation & PRD
├── .planning/                    # GSD planning artifacts
├── requirements.txt              # 12 core dependencies
└── pyproject.toml                # Project configuration
```

---

## Data Sources

| Source | Data | Format |
|--------|------|--------|
| FRED (Federal Reserve) | Brent crude, India CPI | API |
| Yahoo Finance | USD/INR exchange rate | API |
| National Stock Exchange (NSE) | FII/FPI flows | Web scrape |
| Reuters, BBC, Al Jazeera | News headlines | RSS |
| Economic Times, Mint | Indian news | RSS |

---

## Roadmap

| Phase | Deliverable | Status |
|-------|-------------|--------|
| **Phase 1** | Production stability, centralized config, error handling, logging | ✅ |
| **Phase 2** | Service/Repository architecture, typed models, modular pages | ✅ |
| **Phase 3** | Analytics engine, deterministic risk scoring, Crisis Overview | ✅ |
| **Phase 4** | Automated testing framework (418 tests, 90% coverage) | ✅ |
| **Phase 5** | 18-sector scoring, economic dependency graph, Sector Heatmap | ✅ |
| **Phase 6** | 6 built-in scenarios, 4-horizon forecasts, impact propagation | ✅ |
| **Phase 7** | **Ask the Analyst (RAG)** — hybrid LLM, ChromaDB, FAQ fallback | ✅ |
| **Phase 8** | Monte Carlo simulation, real sector ETF data | Planned |

---

## Case Study

See [CASESTUDY.md](CASESTUDY.md) for a detailed walkthrough of the project genesis, architecture decisions, engineering challenges, and outcomes.

---

## Engineering Highlights

- **418 automated tests** — 100% pass rate, 90% non-page code coverage
- **30 typed data models** — All service boundaries are strongly typed with dataclasses
- **9 services** — Modular, stateless, deterministic, independently testable
- **5 dashboard pages** — Crisis Overview, Oil Price Shock, India Macro, Sector Heatmap, Scenario Simulator
- **Ask the Analyst sidebar** — Global RAG chat panel with semantic search over the knowledge base
- **6 built-in scenarios** — Baseline, Escalation, Worst Case, Rapid Recovery, Supply Chain Recovery, Global Recession
- **18 sector sensitivity profiles** — Each with oil, currency, inflation, FII sensitivities and import/export exposure
- **14 economic dependencies** — Direct, indirect, and feedback relationship types
- **Zero runtime bugs** — Graceful degradation for all empty/missing data states
- **Static analysis clean** — ruff 0 errors, mypy 0 errors across all source files
- **Incremental build** — Each phase preserves and extends the previous, with full regression protection

---

## Known Limitations

- **Sensitivity profiles are heuristic estimates** — not calibrated against real sector ETF data
- **Deterministic point estimates** — no probabilistic or Monte Carlo modeling yet
- **Static dependency graph** — economic relationships don't adapt to scenario conditions
- **No CI/CD pipeline** — test suite is CI-ready but not automated
- **Stale data** — datasets may exceed 90-day threshold; run `collect_data.py` before deployment
- **FRED API key** — must be rotated before any public deployment
- **No real-time data** — data is refreshed manually via collection scripts
- **No persistence layer** — all data is file-based; no SQL database

---

## License

MIT License. See [LICENSE](LICENSE) for details.

---

> **GitHub Repo Description (update manually):**
> 
> *AI-ready geopolitical and macroeconomic intelligence platform with RAG-powered analyst chat. Analyzes how global events like Strait of Hormuz disruptions affect India's economy, financial markets, and 18 key sectors — featuring deterministic scenario simulation, sector heatmaps, and natural language query via hybrid LLM (Ollama/OpenAI/Anthropic).*
