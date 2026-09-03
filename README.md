# Hormuz-to-Hyderabad

**Hormuz-to-Hyderabad** is an AI-powered geopolitical and macroeconomic intelligence platform that analyzes how global events—such as disruptions in the Strait of Hormuz—propagate through the Indian economy and impact industries, businesses, and financial markets.

Rather than simply visualizing historical data, the platform combines real-time market data, macroeconomic indicators, deterministic analytics, sector intelligence, and scenario simulation to help users understand **what is happening, why it is happening, and what could happen next**.

The system continuously ingests data from multiple public sources, including Brent crude prices, USD/INR exchange rates, inflation data, foreign institutional investment (FII) flows, and global news feeds. It processes this information through a modular analytics engine to generate executive summaries, economic risk assessments, sector-level impact analysis, and forward-looking scenario simulations.

---

## Architecture

```
User (Browser)
     │
     ▼
┌─────────────────────────────────────────────┐
│  Streamlit Dashboard  (app/app.py)          │
│  ┌─────────┐  ┌─────────────────────────┐   │
│  │ Pages   │  │  Components             │   │
│  │  • Crisis Overview (Phase 3)         │   │
│  │  • Oil Price Shock                    │   │
│  │  • India Macro Scorecard              │   │
│  │  • Sector Heatmap (Phase 5)           │   │
│  │  • Scenario Simulator (Phase 6)       │   │
│  └────┬────┘  └─────────────────────────┘   │
└───────┼──────────────────────────────────────┘
        │
        ▼
┌─────────────────────────────────────────────┐
│  Service Layer  (app/services/)             │
│  • MarketService       — Market data queries│
│  • AnalysisService     — Oil analysis       │
│  • AnalyticsService    — Risk scoring,      │
│                          trends, insights   │
│  • SectorImpactEngine  — 18-sector scoring  │
│  • EconomicIntelligence— Sector heatmap     │
│  • ScenarioEngine      — Simulation/forecast│
│  • CollectionService   — External API fetch │
└───────┬──────────────────────────────────────┘
        │
        ▼
┌─────────────────────────────────────────────┐
│  Repository Layer (app/repositories)        │
│  • CsvRepository  (CSV → DataFrame)         │
└───────┬──────────────────────────────────────┘
        │
        ▼
┌─────────────────────────────────────────────┐
│  Data Sources                               │
│  FRED (Brent, CPI)  │  yfinance (USD/INR)  │
│  NSE  (FII flows)   │  RSS (news)          │
└─────────────────────────────────────────────┘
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
| **Data Quality Monitoring** | Freshness tracking with stale data warnings and confidence scoring | Phase 3 |

---

## Tech Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| Dashboard | Streamlit | Interactive web UI |
| Charts | Plotly | Interactive visualizations |
| Data Processing | pandas | Data manipulation |
| External APIs | fredapi, yfinance, requests, feedparser | Market data, news |
| Testing | pytest, coverage, ruff, mypy | Quality pipeline |

---

## Setup

### Prerequisites

- Python 3.12+
- [A FRED API key](https://fred.stlouisfed.org/docs/api/api_key.html) (free)

### Installation

```bash
# Clone the repository
git clone <repo-url>
cd hormuz-to-hyderabad

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env and add your FRED_API_KEY
```

### Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `FRED_API_KEY` | Yes | Federal Reserve Economic Data API key |

---

## Running

### 1. Collect Data

```bash
python scripts/collect_data.py
```

Downloads Brent crude (FRED), USD/INR (Yahoo Finance), India CPI (FRED), FII flows (NSE), and news headlines (RSS). Saves to `data/`.

### 2. Generate Oil Analysis Chart

```bash
python scripts/analyze_oil.py
```

Reads `data/brent_crude.csv`, computes war impact metrics, generates interactive chart at `visuals/brent_shock.html`.

### 3. Launch Dashboard

```bash
streamlit run app/app.py
```

Navigate to `http://localhost:8501` in your browser. Five dashboard pages are available:
- Crisis Overview
- Oil Price Shock
- India Macro Scorecard
- Sector Heatmap
- Scenario Simulator

Plus a global **Ask the Analyst** chat panel in the sidebar for natural language queries about scenarios, sectors, and methodology.

---

## Testing

```bash
# Run full test suite
coverage run -m pytest tests/

# Run with coverage report
coverage report

# Static analysis
ruff check app/ config/ utils/ tests/
mypy app/
```

418 tests pass with 90% non-page code coverage. Full quality pipeline: ruff 0 errors, mypy 0 errors.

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
├── config/                       # Centralized configuration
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

### Phase 1 — Production Stability ✅
Runtime bug fixes, centralized configuration, error handling for all external APIs, structured logging, dependency cleanup (147 → 8 packages).

### Phase 2 — Architecture & Engineering Refactor ✅
Service/Repository architecture, typed data models, modular page structure, README and documentation.

### Phase 3 — Analytics Engine & Crisis Overview ✅
`AnalyticsService` with deterministic risk scoring, trend analysis, data freshness, insight generation. Crisis Overview dashboard page.

### Phase 4 — Automated Testing Framework ✅
Comprehensive testing framework: 384 tests, 90% non-page coverage. pytest, coverage, ruff, mypy configured.

### Phase 5 — Economic Intelligence & Sector Heatmap ✅
18-sector sensitivity profiles, deterministic scoring engine, economic dependency graph, interactive sector heatmap page.

### Phase 6 — Scenario Intelligence & Forecast Engine ✅
6 built-in scenarios, 4-horizon forecasting, impact propagation through dependency graph, comparative analysis, data-driven recommendations for 7 audience categories.

### Phase 7 — Ask the Analyst (RAG) ✅
Natural language query panel with hybrid LLM support (Ollama local → OpenAI/Anthropic cloud fallback). Includes pre-computed FAQ fallback, ChromaDB knowledge base, and contextual awareness of current page and active scenario.

### Phase 8 — Planned
- **Monte Carlo Simulation** — Probabilistic scenario forecasting
- **Real sector ETF data** — Replace heuristic sensitivity profiles with yfinance

---

## Engineering Highlights

- **418 automated tests** — 100% pass rate, 90% non-page code coverage
- **30 typed data models** — All service boundaries are strongly typed with dataclasses
- **9 services** — Modular, stateless, deterministic, independently testable
- **5 dashboard pages** — Crisis Overview, Oil Price Shock, India Macro, Sector Heatmap, Scenario Simulator
- **Ask the Analyst sidebar** — Global RAG chat panel on every page
- **6 built-in scenarios** — Baseline, Escalation, Worst Case, Rapid Recovery, Supply Chain Recovery, Global Recession
- **18 sector sensitivity profiles** — Each with oil, currency, inflation, FII sensitivities and import/export exposure
- **14 economic dependencies** — Direct, indirect, and feedback relationship types
- **Zero runtime bugs** — Graceful degradation for all empty/missing data states
- **Static analysis clean** — ruff 0 errors, mypy 0 errors across all source files
- **Incremental build** — Each phase preserves and extends the previous, with full regression protection

---

## Known Limitations

- **Sensitivity profiles are heuristic estimates** — not calibrated against real sector ETF data
- **Deterministic point estimates** — no probabilistic or Monte Carlo modeling
- **Static dependency graph** — economic relationships don't adapt to scenario conditions
- **No CI/CD pipeline** — test suite is CI-ready but not automated
- **Stale data** — all datasets exceed 90-day threshold; run `collect_data.py` before deployment
- **FRED API key** — must be rotated before any public deployment
- **No real-time data** — data is refreshed manually via collection scripts
- **No persistence layer** — all data is file-based; no SQL database

---

## License

MIT License. See `LICENSE` for details.
