# Hormuz-to-Hyderabad — Project Summary

## Overview

**Hormuz-to-Hyderabad** is an AI-powered geopolitical and macroeconomic intelligence platform that analyzes how global events—such as disruptions in the Strait of Hormuz—propagate through the Indian economy and impact industries, businesses, and financial markets.

Built from a prototype MVP through 6 engineering phases, the platform transforms raw market data into actionable intelligence: executive summaries, economic risk assessments, sector-level impact analysis, and forward-looking scenario simulations.

---

## Architecture

```
UI Layer (Streamlit)
  ├── 5 dashboard pages
  ├── 7 reusable UI components
  └── No business logic in UI
        │
Service Layer (7 services)
  ├── MarketService          — Market data queries
  ├── AnalysisService        — Oil analysis
  ├── AnalyticsService       — Risk scoring, trends, insights
  ├── SectorImpactEngine     — 18-sector scoring (stateless)
  ├── EconomicIntelligence   — Sector heatmap orchestrator
  ├── ScenarioEngine         — Simulation & forecasting (stateless)
  └── CollectionService      — External API fetching
        │
Repository Layer
  ├── CsvRepository          — CSV → DataFrame
  └── Abstract BaseRepository — Interface for future SQL
        │
Data Sources
  ├── FRED (Brent crude, CPI)
  ├── Yahoo Finance (USD/INR)
  ├── NSE (FII flows)
  └── RSS feeds (news)
```

---

## Features Implemented

### 1. Geopolitical Risk Dashboard (Phase 3)
- Executive summary with risk classification
- 5-component risk scoring (oil, currency, inflation, FII, data quality)
- 5-category auto-generated insights
- Chronological event timeline
- Data freshness monitoring

### 2. Economic Sector Intelligence (Phase 5)
- 18 sector sensitivity profiles (IT, Banking, Energy, Aviation, etc.)
- Deterministic 0-100 scoring with direction classification
- Macro baseline (40%) + sector-specific (60%) scoring formula
- Interactive heatmap with grid/table views and drill-down
- Economic dependency graph with 14 relationships

### 3. Scenario Simulation & Forecasting (Phase 6)
- 6 built-in scenarios (Baseline, Escalation, Worst Case, Rapid Recovery, Supply Chain Recovery, Global Recession)
- Custom scenario builder with 7 configurable parameters
- 4-horizon forecasting (30/90/180 days, 12 months)
- Impact propagation through dependency graph
- Comparative scenario analysis (winners/losers)
- Data-driven recommendations for 7 audience categories

### 4. Automated Data Collection (Phase 1-2)
- FRED API integration for Brent crude and CPI
- Yahoo Finance for USD/INR
- NSE web scraping for FII flows
- RSS feed aggregation for news
- Graceful degradation for all failure modes

### 5. Testing & Quality (Phase 4-6)
- 384 automated tests (100% pass rate)
- 90% non-page code coverage
- ruff 0 errors, mypy 0 errors
- Regression protection across all 6 phases

---

## Technology Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| Dashboard | Streamlit | Interactive web UI |
| Charts | Plotly | Interactive visualizations |
| Data Processing | pandas | Data manipulation |
| External APIs | fredapi, yfinance, requests, feedparser | Market data, news |
| Testing | pytest, coverage, ruff, mypy | Quality pipeline |
| Python | 3.12+ | Runtime |

---

## Project Structure

```
hormuz-to-hyderabad/
├── app/                          # Streamlit application
│   ├── app.py                    # Entry point, navigation
│   ├── pages/                    # 5 dashboard page modules
│   │   ├── crisis_overview.py    # Executive risk dashboard
│   │   ├── oil_price_shock.py    # War impact on oil
│   │   ├── india_macro.py        # INR, CPI, FII trends
│   │   ├── sector_heatmap.py     # 18-sector impact grid
│   │   └── scenario_simulator.py # What-if simulation
│   ├── components/               # 7 reusable UI components
│   │   ├── charts.py             # Line chart helper
│   │   ├── heatmap.py            # Sector tile grid/table
│   │   ├── insights.py           # Severity-coded cards
│   │   ├── metrics.py            # Metric row rendering
│   │   ├── risk.py               # Risk gauge with breakdown
│   │   ├── scenario_components.py # Forecast, recs, propagation
│   │   └── timeline.py           # Event timeline
│   ├── services/                 # 7 business logic services
│   │   ├── analytics_service.py  # Risk scoring, trends
│   │   ├── analysis_service.py   # Oil analysis
│   │   ├── collection_service.py # External API fetching
│   │   ├── economic_intelligence.py # Sector heatmap
│   │   ├── market_service.py     # Market data queries
│   │   ├── scenario_engine.py    # Simulation & forecasting
│   │   └── sector_impact_engine.py # 18-sector scoring
│   ├── repositories/             # Data access layer
│   │   ├── base.py               # Abstract repository
│   │   └── csv_repository.py     # CSV-backed implementation
│   └── models/                   # 27 typed data models
│       ├── analytics.py          # CrisisAssessment, RiskAssessment
│       ├── market_data.py        # MacroSnapshot, OilShockMetrics
│       ├── news.py               # NewsItem
│       ├── scenario.py           # ScenarioInput, ForecastPoint, etc.
│       └── sector.py             # SectorImpact, SectorHeatmap
├── scripts/                      # CLI entry points
│   ├── collect_data.py           # Data collection
│   └── analyze_oil.py            # Oil analysis
├── config/                       # Centralized configuration
│   ├── settings.py               # Environment validation
│   ├── constants.py              # WAR_START, timeouts
│   ├── paths.py                  # File paths
│   └── sources.py                # API endpoints, RSS feeds
├── utils/                        # Shared utilities
│   ├── logging.py                # Structured logging
│   └── validation.py             # Data validation
├── tests/                        # 384 tests, 18 files
│   ├── unit/                     # 15 test files
│   ├── integration/              # 2 test files
│   └── regression/               # 1 test file
├── fixtures/                     # 7 test CSV fixtures
├── data/                         # CSV datasets (gitignored)
├── .env.example                  # Environment template
├── requirements.txt              # 8 core dependencies
├── pyproject.toml                # Project config
├── README.md                     # This file
├── LICENSE                       # MIT License
└── .gitignore                    # Git ignore rules
```

---

## Engineering Highlights

- **Production-grade architecture**: UI → Services → Repositories → Data with strict layer separation
- **384 automated tests**: 100% pass rate, 90% non-page coverage, full regression suite
- **27 typed dataclass models**: Strong typing at all service boundaries
- **7 modular services**: Stateless where possible, independently testable
- **5 live dashboard pages**: Built incrementally over 6 phases
- **18 sector sensitivity profiles**: Each with 11 configurable parameters
- **6 built-in scenarios**: Documented assumptions, confidence levels, and rationale
- **14 economic dependencies**: Direct, indirect, and feedback propagation
- **Zero runtime bugs**: Graceful degradation for all empty/missing data states
- **Zero static analysis warnings**: ruff 0 errors, mypy 0 errors across all source files
- **Incremental, regression-protected builds**: Each phase preserves and extends the previous

---

## Project Evolution (6 Phases)

| Phase | Focus | Tests | Coverage | Pages |
|-------|-------|-------|----------|-------|
| Pre-P1 | Skeleton | 0 | 0% | 2 stubs |
| P1 | Production Stability | 0 | 0% | 2 |
| P2 | Architecture Refactor | 0 | 0% | 3 |
| P3 | Analytics Engine | 0 | 0% | 3 |
| P4 | Testing Framework | 246 | 82% | 3 |
| P5 | Sector Intelligence | 318 | 87% | 4 |
| P6 | Scenario Simulation | 384 | 90%* | 5 |
| **v1.0** | **Release** | **384** | **90%*** | **5** |

*Non-page coverage. Overall: 79% (pages excluded by design — Streamlit runtime requirement).

---

## Known Limitations

1. **Heuristic sensitivity profiles**: Not calibrated against real sector ETF data
2. **Deterministic point estimates**: No probabilistic or Monte Carlo modeling
3. **Static dependency graph**: Economic relationships don't adapt to scenario conditions
4. **No CI/CD pipeline**: Suite is CI-ready but not automated
5. **Stale data**: All datasets exceed 90-day threshold
6. **FRED API key**: Must be rotated before public deployment
7. **No real-time data**: Manual refresh via collection scripts
8. **File-based storage**: No SQL database persistence

---

## Future Roadmap

### Phase 7 — Ask the Analyst (RAG)
Natural language query interface for scenario results, engine explanations, and propagation chains using Retrieval-Augmented Generation.

### Phase 8 — Monte Carlo Simulation
Add probabilistic distributions to scenario forecasts for confidence intervals and risk distributions.

### Phase 9 — Real Sector ETF Data
Replace heuristic sensitivity profiles with yfinance sector index data for data-driven sector scoring.

### Phase 10 — SQL Persistence
Migrate from CSV file storage to SQL database for queryability, history, and concurrent access.

### Phase 11 — Historical Replay
Support replaying historical scenarios against current conditions to validate model accuracy.

### Phase 12 — CI/CD & Deployment
GitHub Actions pipeline, Docker containerization, cloud deployment configuration.

---

## About

Built as a demonstration of AI-powered geopolitical intelligence engineering. Combines data engineering, deterministic analytics, scenario simulation, and production-grade software engineering practices.

**Engineering principles applied:**
- Layered architecture with strict separation of concerns
- Stateless, deterministic service design
- Strong typing at all module boundaries
- Graceful degradation over crash-on-failure
- Test-driven quality with comprehensive automated testing
- Incremental, regression-protected feature delivery
- Documented assumptions and methodology for every analytic component
