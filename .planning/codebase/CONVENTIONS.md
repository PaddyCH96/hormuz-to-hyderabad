---
focus: quality
date: 2026-07-08
---

# Coding Conventions: Hormuz-to-Hyderabad

## Python Style

- **Line length**: 120 characters (ruff default: 88 for tests)
- **Imports**: Standard library → third-party → local, separated by blank line
- **Type hints**: Required on all function signatures; mypy strict mode
- **Docstrings**: Module-level only, not required on every method
- **f-strings**: Preferred over `.format()` or `%` formatting

## Code Patterns

### Error Handling
- External API calls wrapped in `try/except` with `logger.error()`
- Empty DataFrames handled via `if df.empty:` guards before `.iloc[-1]`
- Missing CSVs handled by `utils.validation.safe_read_csv()` → returns empty DF + warning
- Graceful degradation preferred over crashing

### Data Validation
- `safe_read_csv(path, name)` — file not found → empty DF + `[WARNING]` log
- `validate_dataframe(df, required_columns)` — missing columns → warning
- All public service methods validate inputs before processing

### Caching
- `@st.cache_data(ttl=300)` on expensive service methods
- Cached data auto-invalidates after 5 minutes
- Services are the caching boundary (not pages, not repositories)

### Models
- Dataclasses for all service boundary types (`@dataclass`)
- `__post_init__` for computed fields (e.g., risk level from score)
- `.asdict()` serializable for all models
- Models have no methods that modify state (immutable by convention)

### Services
- Constructor injection for repository dependencies
- Stateless design where possible (pure functions of inputs)
- Single-responsibility per service
- Services raise `ValueError` for invalid inputs, never crash

### Streamlit Pages
- Each page is a module with a `render_*()` function
- Pages call exactly 1-2 service methods to get data
- Pages decompose rendering into component calls
- Pages never import `pandas`, `config.paths`, or repository modules

## Layer Isolation Rules

```
UI (pages/components) → Services → Repositories → Data
UI (pages/components) → Models (read only)
```

- Pages never call repositories directly
- Pages never read CSVs
- Services never import UI modules
- No circular imports (verified by import validation tests)

## Testing Conventions

- Test files named `test_<module>.py`
- `conftest.py` for shared fixtures (DataFrames, mocks, env setup)
- Mock external APIs (`unittest.mock.patch`)
- Integration tests for end-to-end pipeline verification
- Regression tests for cross-phase invariant protection
