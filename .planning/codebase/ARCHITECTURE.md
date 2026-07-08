---
focus: arch
date: 2026-07-08
---

# Architecture: Hormuz-to-Hyderabad

## System Pattern: Layered Service/Repository

```
User (browser)
  │
  ▼
app/app.py                ← Navigation + page routing (thin)
  │
  ├── app/pages/          ← Page-level UI composition
  │   │
  │   └── app/components/ ← Reusable UI widgets (charts, metrics, risk gauges)
  │           │
  │           ▼
  │     app/services/     ← Business logic (stateless where possible)
  │           │
  │           ├── app/models/       ← Typed dataclasses (27 models)
  │           │
  │           └── app/repositories/ ← Data access abstraction
  │                   │
  │                   ▼
  │             data/*.csv          ← Raw CSV files
  │
  ├── config/             ← Centralized settings, constants, paths, sources
  ├── utils/              ← Shared helpers (logging, validation)
  └── scripts/            ← CLI entry points (data collection, analysis)
```

## Layer Responsibilities

| Layer | Directory | Responsibility | Rule |
|-------|-----------|----------------|------|
| Entry Point | `app/app.py` | Navigation, page routing, sidebar | Never contains business logic |
| Pages | `app/pages/` | One module per dashboard page | Never calls services/repos directly |
| Components | `app/components/` | Reusable Streamlit widgets | Stateless rendering functions |
| Services | `app/services/` | Business logic, orchestration | Single-responsibility, stateless where possible |
| Models | `app/models/` | Typed dataclasses for data contracts | 27 models across 5 files |
| Repositories | `app/repositories/` | Data access abstraction | CSV-backed; future SQL via same interface |
| Config | `config/` | Environment, constants, paths, sources | Centralized, no hardcoded values |
| Utils | `utils/` | Logging setup, data validation | Shared helpers only |
| Scripts | `scripts/` | CLI entry points | Thin wrappers calling services |

## Key Architectural Decisions

### Service Design
- Services compose via constructor injection (repositories instantiated in `__init__`)
- `SectorImpactEngine` and `ScenarioEngine` are **stateless** — pure functions of their inputs
- `AnalyticsService`, `MarketService`, `AnalysisService` are stateful (hold repo references)
- `EconomicIntelligenceService` is an orchestrator composing `AnalyticsService` + `SectorImpactEngine`
- Expensive computations cached with `@st.cache_data(ttl=300)`

### Data Flow
1. Pages call services → get typed models
2. Services call repositories → get DataFrames
3. Services transform → return typed models
4. Components render → from models/DataFrames
5. No page ever calls `pd.read_csv()` directly

### Dashboard Pages (5 of 6 live)
- `crisis_overview.py` — Executive summary, risk gauge, timeline
- `oil_price_shock.py` — War impact on oil prices
- `india_macro.py` — INR, CPI, FII trends
- `sector_heatmap.py` — 18-sector impact grid
- `scenario_simulator.py` — What-if simulation (missing: Ask the Analyst)

### Scripts
- `collect_data.py` — Collects fresh data from all sources
- `analyze_oil.py` — Generates oil shock chart
