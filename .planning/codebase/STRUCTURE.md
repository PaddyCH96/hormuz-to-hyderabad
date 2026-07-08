---
focus: arch
date: 2026-07-08
---

# Directory Structure: Hormuz-to-Hyderabad

```
hormuz-to-hyderabad/
├── app/                          # Streamlit application (43 source files)
│   ├── __init__.py
│   ├── app.py                    # Entry point, page routing (~60 lines)
│   ├── pages/                    # 5 dashboard page modules
│   │   ├── __init__.py
│   │   ├── crisis_overview.py    # Executive risk dashboard
│   │   ├── oil_price_shock.py    # War impact on oil
│   │   ├── india_macro.py        # INR, CPI, FII trends
│   │   ├── sector_heatmap.py     # 18-sector impact grid
│   │   └── scenario_simulator.py # What-if simulation (5/6)
│   ├── components/               # 7 reusable UI components
│   │   ├── __init__.py
│   │   ├── charts.py             # Line chart helper
│   │   ├── heatmap.py            # Sector tile grid/table
│   │   ├── insights.py           # Severity-coded cards
│   │   ├── metrics.py            # Metric row rendering
│   │   ├── risk.py               # Risk gauge with breakdown
│   │   ├── scenario_components.py# Forecast, recs, propagation
│   │   └── timeline.py           # Event timeline
│   ├── services/                 # 7 business logic services
│   │   ├── __init__.py
│   │   ├── collection_service.py # External API fetching
│   │   ├── market_service.py     # Market data queries
│   │   ├── analysis_service.py   # Oil analysis
│   │   ├── analytics_service.py  # Risk scoring, trends, insights
│   │   ├── sector_impact_engine.py # 18-sector scoring (stateless)
│   │   ├── economic_intelligence.py # Sector heatmap orchestrator
│   │   └── scenario_engine.py    # Simulation & forecasting (stateless)
│   ├── repositories/             # Data access layer
│   │   ├── __init__.py
│   │   ├── base.py               # Abstract repository interface
│   │   └── csv_repository.py     # CSV-backed implementation
│   └── models/                   # 27 typed data models (5 files)
│       ├── __init__.py
│       ├── analytics.py          # CrisisAssessment, RiskAssessment, etc.
│       ├── market_data.py        # MacroSnapshot, OilShockMetrics
│       ├── news.py               # NewsItem
│       ├── scenario.py           # ScenarioInput, ForecastPoint, etc. (12 models)
│       └── sector.py             # SectorImpact, SectorHeatmap, etc.
├── config/                       # Centralized configuration
│   ├── __init__.py
│   ├── settings.py               # Environment validation (FRED_API_KEY)
│   ├── constants.py              # WAR_START (2026-02-27), API_TIMEOUT
│   ├── paths.py                  # File paths (CSV locations, output dirs)
│   └── sources.py                # API endpoints, RSS feeds
├── utils/                        # Shared utilities
│   ├── __init__.py
│   ├── logging.py                # Structured logging setup
│   └── validation.py             # safe_read_csv, validate_dataframe
├── scripts/                      # CLI entry points
│   ├── __init__.py
│   ├── collect_data.py           # Data collection from all sources
│   └── analyze_oil.py            # Oil analysis + chart generation
├── tests/                        # 18 test files, 384 tests
│   ├── conftest.py               # Fixtures: CSV paths, DataFrames, mocks
│   ├── fixtures/                 # 7 test CSV files
│   │   ├── brent_test.csv
│   │   ├── usd_inr_test.csv
│   │   ├── cpi_test.csv
│   │   ├── fii_test.csv
│   │   ├── news_test.csv
│   │   ├── single_brent.csv
│   │   └── empty.csv
│   ├── unit/                     # 15 unit test files
│   │   ├── test_models.py
│   │   ├── test_repositories.py
│   │   ├── test_market_service.py
│   │   ├── test_analysis_service.py
│   │   ├── test_analytics_service.py
│   │   ├── test_collection_service.py
│   │   ├── test_config.py
│   │   ├── test_utils.py
│   │   ├── test_components.py
│   │   ├── test_sector_models.py
│   │   ├── test_sector_impact_engine.py
│   │   ├── test_economic_intelligence.py
│   │   ├── test_heatmap_component.py
│   │   ├── test_scenario_models.py
│   │   └── test_scenario_engine.py
│   ├── integration/              # 2 integration test files
│   │   ├── test_data_pipeline.py
│   │   └── test_sector_pipeline.py
│   └── regression/               # 1 regression test file
│       └── test_regression.py
├── data/                         # CSV datasets (gitignored)
│   ├── brent_crude.csv
│   ├── usd_inr.csv
│   ├── india_cpi.csv
│   ├── fii_flows.csv
│   └── news_headlines.csv
├── config/                       # Configuration files
│   ├── .coveragerc
│   └── pyproject.toml
├── assets/                       # Static assets
├── docs/                         # Documentation directory
├── htmlcov/                      # Coverage reports (gitignored)
├── visuals/                      # Generated charts
├── venv/                         # Virtual environment (gitignored)
├── .env                          # Environment variables (gitignored)
├── .env.example                  # Environment template
├── .gitignore
├── .coverage
├── pyproject.toml                # Project metadata, tool config
├── requirements.txt              # 8 pinned dependencies
├── README.md
├── LICENSE                       # MIT
├── CHANGELOG.md
└── CLAUDE.md
```

## Naming Conventions

- **Python files**: snake_case
- **Classes**: PascalCase
- **Functions/methods**: snake_case
- **Constants**: UPPER_SNAKE_CASE
- **Private methods**: `_leading_underscore`
- **Test files**: `test_<module>.py`
- **Page render functions**: `render_<page_name>()`
