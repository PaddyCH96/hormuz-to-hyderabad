---
focus: quality
date: 2026-07-08
---

# Testing: Hormuz-to-Hyderabad

## Test Suite Overview

- **384 tests** across 18 files — 100% pass rate
- **Suite runtime**: 7.27s
- **Coverage**: 90% non-page, 79% overall

## Test Structure

```
tests/
├── conftest.py              # Shared fixtures (8 CSV paths, 5 DataFrames, mocks)
├── fixtures/                # 7 test CSV fixtures
│   ├── brent_test.csv       # Valid Brent data
│   ├── usd_inr_test.csv     # Valid USD/INR data
│   ├── cpi_test.csv         # Valid CPI data
│   ├── fii_test.csv         # Valid FII data
│   ├── news_test.csv        # Valid news data
│   ├── single_brent.csv     # Edge case: single row
│   └── empty.csv            # Edge case: empty file
├── unit/                    # 15 files, 340 tests
├── integration/             # 2 files, 17 tests
└── regression/              # 1 file, 27 tests
```

## Distribution by Layer

| Layer | Tests | Files |
|-------|-------|-------|
| Service/Engine tests | ~157 | 7 files |
| Model tests | ~58 | 3 files |
| Component tests | ~21 | 2 files |
| Repository tests | ~14 | 1 file |
| Config/Utils tests | ~40 | 2 files |
| Integration | ~17 | 2 files |
| Regression | ~27 | 1 file |

## Testing Practices

- **Mocking**: External APIs mocked with `unittest.mock.patch` in `conftest.py`
- **Fixtures**: Shared across test files via `conftest.py`
- **Determinism**: All services are deterministic — same inputs = same outputs
- **Edge cases**: Empty DataFrames, single-row data, missing files, invalid columns
- **Streamlit**: Pages and components not tested (require Streamlit runtime)

## Key Coverage Targets

| Module | Coverage | Status |
|--------|----------|--------|
| `scenario_engine.py` | 98% | ✅ |
| `sector_impact_engine.py` | 100% | ✅ |
| `analytics_service.py` | 98% | ✅ |
| `analysis_service.py` | 100% | ✅ |
| `market_service.py` | 97% | ✅ |
| `economic_intelligence.py` | 95% | ✅ |
| All model files | 100% | ✅ |
| All component files | 100% | ✅ |
| **Non-page overall** | **90%** | ✅ |

## Running Tests

```bash
# Run all tests with coverage
coverage run -m pytest tests/ -q

# Run specific test file
pytest tests/unit/test_scenario_engine.py -v

# Static analysis
ruff check .
mypy app/
```
