# Final Changelog — Hormuz-to-Hyderabad v1.0.0

**Date:** 2026-07-06
**Summary:** 6 phases from MVP to production-ready geopolitical intelligence platform

---

## Phase 6 — Scenario Intelligence & Forecast Engine

### Added
- Scenario models: `ScenarioInput`, `ForecastPoint`, `SectorForecast`, `ImpactPropagationNode/Result`, `ScenarioComparison`, `Recommendation`, `BUILTIN_SCENARIOS` (6 scenarios)
- `ScenarioEngine` — Full simulation service: run_scenario, compare_scenarios, generate_recommendations, impact propagation
- Scenario Simulator page — 3-tab interface (Built-in, Custom, Compare)
- 7 scenario UI components (forecast table, sector comparison, recommendation cards, propagation view)
- 60 new tests (unit + regression)

### Changed
- app.py: 5/6 pages live ("30-Day Scenario Model" now maps to Scenario Simulator)
- All __init__.py files updated with new exports

### Metrics
- Tests: 384 (+66)
- Non-page coverage: 90%
- Pages live: 5/6

---

## Phase 5 — Economic Intelligence Engine & Sector Heatmap

### Added
- Sector models: `SectorImpact`, `SectorHeatmap`, `SectorSensitivity`, `ExposureLevel`, `ExpectedDirection`, `EconomicDependency`, `DependencyType`
- `SectorImpactEngine` — 18-sector deterministic scoring engine
- `EconomicIntelligenceService` — Sector heatmap orchestrator
- Sector Heatmap page with grid/table/drill-down
- Heatmap UI components
- 64 new tests
- `ECONOMIC_INTELLIGENCE_REVIEW.md`

### Changed
- 4/6 pages live
- All __init__.py files updated

### Metrics
- Tests: 318 (+72)
- Coverage: 87%
- Source files: 37

---

## Phase 4 — Automated Testing Framework

### Added
- `pyproject.toml` with pytest, coverage, ruff, mypy configuration
- 223 unit tests, 8 integration tests, 15 regression tests
- 7 CSV fixture files
- `conftest.py` with mock services, fixtures, and streamlit cache monkeypatch
- `TESTING_STRATEGY.md`, `COVERAGE_REPORT.md`, `PHASE_4_COMPLETION_REPORT.md`
- Bug fix: empty DataFrame crash in `compute_war_impact()`
- Bug fix: unused imports in analytics_service and analysis_service

### Metrics
- Tests: 246 (from 0)
- Coverage: 82%
- Production files: 32

---

## Phase 3 — Analytics Engine & Crisis Overview

### Added
- `AnalyticsService` — Risk scoring (5 components), trend analysis (4 directions), data freshness tracking, 5-category insight generation, timeline construction, executive summary generation
- 8 analytics models: `CrisisAssessment`, `RiskAssessment`, `TrendResult`, `DataFreshness`, `TimelineEvent`, `Insight`, `RiskLevel`, `TrendDirection`
- Crisis Overview dashboard page (6 sections)
- 3 reusable UI components: timeline, insights, risk gauge
- `ANALYTICS_ENGINE_REVIEW.md`

### Changed
- 3/6 pages live

### Metrics
- Risk scoring: 5 weighted components
- Insights: 5 categories auto-generated
- Timeline: 5 event types

---

## Phase 2 — Architecture & Engineering Refactor

### Added
- Service layer: `MarketService`, `AnalysisService`, `CollectionService`
- Repository layer: `CsvRepository` with abstract `BaseRepository`
- 3 typed models: `MacroSnapshot`, `OilShockMetrics`, `NewsItem`
- 5 page/component modules: oil_price_shock, india_macro, metrics, charts, timeline
- `ARCHITECTURE_REVIEW.md`, `CLAUDE.md`, comprehensive README

### Changed
- `app/app.py`: From 114-line monolith to 60-line entry point
- `notebooks/` renamed to `scripts/`
- All paths, constants, sources centralized in `config/`

### Metrics
- Python files: 22 (from 9)
- Single-responsibility modules: 91% (from 56%)
- Direct UI→Data calls: 0 (from 3)

---

## Phase 1 — Production Stability Sprint

### Added
- `config/` package: settings, constants, paths, sources
- `utils/` package: logging, validation
- Error handling for all 4 external APIs
- Graceful degradation for empty/missing data
- WAR_START constant centralized in config

### Fixed
- B1: `IndexError` on empty USD/INR DataFrame
- B2: `IndexError` on empty CPI/FII DataFrames
- B3: Hardcoded `'netValue'` column name
- B4: FRED/yfinance calls with zero error handling
- B5: `IndexError` in oil analysis
- B6: FII CSV date parsing failure
- B7: NSE API structure brittleness

### Cleaned
- Dependencies: 147 → 8 packages
- Dead imports: `BeautifulSoup` removed
- Duplicated constants: `WAR_START` centralized
- Float precision: USD/INR CSV cleaned

---

## Pre-Phase 1 State

Initial state: 3.4/10 project score
- 147 packages in requirements.txt (most unused)
- Monolithic 114-line app.py with mixed UI/data/business logic
- No typed models, no service layer, no error handling
- 4 API calls with zero error handling
- 6 runtime bugs identified
- 0 tests, 0 docs beyond a CLAUDE.md
