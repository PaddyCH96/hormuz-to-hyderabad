# Hormuz to Hyderabad — Geopolitical Crisis Dashboard

## Project Overview
Analyzes financial data (oil prices, FX, inflation, FII flows) and visualizes insights via a Streamlit dashboard. Tracks the impact of the Hormuz Strait conflict (Feb 2026) on Indian markets.

## Architecture
Service/Repository pattern — UI never reads CSVs directly.

```
app/pages/        → Dashboard page modules
app/components/   → Reusable UI widgets
app/services/     → Business logic (MarketService, AnalysisService, CollectionService)
app/repositories/ → Data access (CsvRepository)
app/models/       → Typed dataclasses
config/           → Centralized settings, constants, paths, sources
utils/            → Logging, data validation
scripts/          → CLI entry points (collect_data.py, analyze_oil.py)
```

## How to Run
```bash
python scripts/collect_data.py          # Download fresh data
python scripts/analyze_oil.py           # Generate oil shock chart
streamlit run app/app.py                # Launch dashboard
```

## Key Principles
- UI is separated from data access via service/repository layers
- All paths, constants, and source URLs are centralized in `config/`
- Every external call is protected with error handling + logging
- Empty/missing data degrades gracefully with warnings
- Typed models at service boundaries (MacroSnapshot, OilShockMetrics)

## What NOT to Do
- Don't read CSV files directly from UI code — use services + repositories
- Don't hardcode paths, constants, or URLs — use config/
- Don't add new dashboard pages without creating a page module
- Don't add tests without using the service layer (not UI)

## Phase 2 Complete
Architecture refactor into modular service/repository/component structure.
