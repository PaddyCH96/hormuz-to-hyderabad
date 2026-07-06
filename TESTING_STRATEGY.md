# Testing Strategy — Hormuz to Hyderabad

## Test Pyramid

```
     ╱╲
    ╱  ╲         15 regression  (protect existing behavior)
   ╱    ╲
  ╱──────╲       8 integration  (pipeline end-to-end)
 ╱        ╲
╱──────────╲    223 unit        (isolated by service/repository)
```

## Structure

```
tests/
├── conftest.py          # Fixtures: 8 CSV paths, 5 DataFrames, mocks, env
├── unit/                # Isolated by class; external APIs mocked
│   ├── test_analytics_service.py  80+ tests — risk, trends, insights
│   ├── test_models.py             18 tests — all 8 models, 2 enums
│   ├── test_repositories.py       14 tests — CSV edge cases
│   ├── test_market_service.py     12 tests — load, snapshot, helpers
│   ├── test_collection_service.py 15 tests — 4 API fetchers mocked
│   ├── test_analysis_service.py   10 tests — Brent war impact
│   ├── test_config.py             25 tests — constants, paths, sources
│   ├── test_utils.py              15 tests — csv, validate, logger
│   └── test_components.py         10 tests — all 5 Streamlit widgets
├── integration/
│   └── test_data_pipeline.py       8 tests — CSV→Service→Analytics
├── regression/
│   └── test_regression.py         15 tests — Phase 1-3 invariants
└── fixtures/
    ├── sample_brent.csv       (12 rows, pre/post war)
    ├── sample_usd_inr.csv     (13 rows)
    ├── sample_cpi.csv         (6 rows)
    ├── sample_fii.csv         (1 row)
    ├── empty.csv
    ├── header_only.csv
    └── invalid.csv
```

## Fixture Design

### CSV Fixtures (8 paths)
- `sample_brent.csv` — 12 rows spanning pre-war (Jan–Feb 2026) and post-war (Mar–Apr 2026); WAR_START = `2026-02-26`
- `sample_usd_inr.csv` — 13 rows with `date`, `usd_inr` columns
- `sample_cpi.csv` — 6 rows of monthly CPI data (`date`, `cpi`)
- `sample_fii.csv` — 1 row (single trading day) with `netValue`
- `empty.csv` — header only, zero rows
- `header_only.csv` — no header, zero rows (for edge-case testing)
- `invalid.csv` — malformed content (fails `pd.to_datetime`)

### DataFrame Fixtures
- `brent_df` — 12 rows, pre/post war split
- `usd_inr_df` — 13 rows
- `cpi_df` — 6 rows
- `fii_df` — 1 row
- `empty_df` — zero rows

### Service Fixtures
- `market_service` — stubs `load_macro_data()` to return fixtures
- `analytics_service` — real `AnalyticsService` wired to stubbed market

### Magic Fixtures (autouse)
- `mock_cache_data` — replaces `st.cache_data` with identity wrapper
- `set_env` — sets `FRED_API_KEY` before any `config.settings` import

## Mocking Strategy

| Dependency | Approach | Location |
|------------|----------|----------|
| `st.cache_data` | Monkeypatch in conftest | `conftest.py` autouse |
| `st.columns`, `st.metric`, `st.plotly_chart` | Manual MagicMock | `test_components.py` |
| `fredapi.Fred()` | `mocker.patch` per test | `test_collection_service.py` |
| `requests.Session.get()` | `side_effect` with real exceptions | `test_collection_service.py` |
| File paths (CSV) | `mocker.patch` module-level vars | integration & regression |
| `CollectionService.__init__` | `__new__()` bypass | `test_collection_service.py` |

## Key Design Decisions

1. **`CollectionService` uses `__new__()`** to avoid real `Fred()` initialization while preserving method scope.
2. **Autouse fixtures** (`mock_cache_data`, `set_env`) run before every test — designed as zero-cost no-ops.
3. **Brent fixture date boundaries** avoid `WAR_START` overlap — pre-war ends before `2026-02-26`, post-war starts after.
4. **FII single-row** design choice: FII trend returns `STABLE` when < 2 rows, `VOLATILE` otherwise.
5. **Risk score floors** prevent zero scores for active datasets: Oil/INR floor 20, CPI floor 30.

## Running Tests

```bash
coverage run -m pytest tests/              # Full suite with coverage
pytest tests/ -q                           # Quick run (no coverage)
pytest tests/unit/ -k "analytics" -v      # Filter tests
coverage report                            # Terminal report
coverage html && open htmlcov/index.html  # HTML report
ruff check app/ tests/ config/ utils/     # Static analysis
```

## Guidelines for Future Tests

- **New services/features** must include ≥1 test file in `tests/unit/`
- **API changes** (new endpoints, data sources) → add integration test
- **Bug fixes** → add regression test (or unit test) before merging
- **Mock external APIs** — never hit real endpoints in tests
- **Use conftest fixtures** — avoid duplicating setup logic
- **Coverage must stay ≥80%** excluding pages/entrypoint
