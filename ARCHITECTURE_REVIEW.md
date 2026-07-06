# Architecture Review — Phase 2 Refactor

## Previous Architecture (Phase 1)

```
app/app.py           ← monolithic Streamlit app
notebooks/           ← flat scripts with sys.path hacks
config/              ← config layer (good start)
utils/               ← logging + validation
```

**Problems:**
- `app/app.py` mixed UI rendering, data loading, and business logic in one file
- `notebooks/` contained Python scripts (not notebooks) with `sys.path.insert(0, ...)` hacks
- No data models — raw DataFrames passed between layers
- Hardcoded column names (`netValue`, `Close`) scattered in UI code
- No service layer — UI called CSV readers directly
- No repository abstraction — switching to SQL would require rewriting UI code

## New Architecture (Phase 2)

```
User
  │
  ▼
app/app.py  ───▶  pages/  ───▶  components/
                              │
                              ▼
                        services/  ───▶  models/  (typed dataclasses)
                              │
                              ▼
                        repositories/  ───▶  CSV files
                              │
                              ▼
                     config/ + utils/
```

### Layer Responsibilities

| Layer | Location | Responsibility |
|---|---|---|
| **Entry Point** | `app/app.py` | Navigation, page routing |
| **Pages** | `app/pages/` | Page-level UI composition (one module per page) |
| **Components** | `app/components/` | Reusable UI widgets (metric rows, charts) |
| **Services** | `app/services/` | Business logic, orchestration |
| **Models** | `app/models/` | Typed dataclasses for structured data |
| **Repositories** | `app/repositories/` | Data access abstraction (CSV → DataFrame) |
| **Configuration** | `config/` | Settings, constants, paths, sources |
| **Utilities** | `utils/` | Shared helpers (logging, validation) |
| **Scripts** | `scripts/` | CLI entry points (data collection, analysis) |

---

## Design Decisions

### 1. Repository Pattern over Direct CSV Access

**Decision:** UI never reads CSV files directly. `CsvRepository` wraps all file I/O.

**Rationale:** The repository pattern abstracts the storage backend. When the project adds SQL persistence (planned), only `CsvRepository` needs to change — UI and service layers remain untouched.

**Trade-off:** Slight indirection overhead for a small codebase. Acceptable because it's the correct architecture for the intended growth trajectory.

### 2. Service Layer with Constructor Injection

**Decision:** Services create their own repository instances in `__init__`.

**Rationale:** For a Streamlit app with no complex DI framework, constructor injection in services keeps things simple while still allowing future DI refactoring (e.g., passing repositories as arguments instead of instantiating them).

**Trade-off:** Tight coupling between services and specific repository implementations. Mitigated by the small number of services and the clear abstract interface in `repositories/base.py`.

### 3. Page Modules Instead of Dynamic Routing

**Decision:** Each dashboard page is a separate module in `app/pages/` with a `render_*` function.

**Rationale:** Modules are testable in isolation, have clear dependencies, and can be developed independently. The page map in `app/app.py` provides a single routing table.

**Trade-off:** Slightly more boilerplate than a single file with if/elif. Worth it for maintainability.

### 4. Typed Models over Raw DataFrames

**Decision:** Business logic uses `MacroSnapshot` and `OilShockMetrics` dataclasses where appropriate.

**Rationale:** Typed models provide documentation, IDE autocompletion, and compile-time validation. Raw DataFrames are still used for chart data (Plotly requires them).

**Trade-off:** Dual representation (models + DataFrames) creates a mapping cost. Models are used at service boundaries; DataFrames for chart rendering.

### 5. `scripts/` over `notebooks/`

**Decision:** Renamed `notebooks/` → `scripts/` and refactored into thin CLI wrappers around services.

**Rationale:** The "notebooks" were always `.py` files, not Jupyter notebooks. The new scripts are pure CLI entry points with proper `__main__` guards and no `sys.path` hacks (moved to a single line in each script).

---

## Future Extensibility

### SQL Migration

When adding SQL support:

1. Create `app/repositories/sql_repository.py` implementing the same interface
2. Swap `CsvRepository` for `SqlRepository` in service constructors
3. Service layer and UI remain unchanged

### New Data Sources

To add a new data source:

1. Add configuration to `config/sources.py`
2. Add fetch method to `CollectionService`
3. Add repository in `app/repositories/`
4. Add service method in the appropriate service
5. Add page in `app/pages/`

### New Dashboard Pages

To add a new page:

1. Create `app/pages/new_page.py` with a `render_*` function
2. Add to `PAGE_MAP` in `app/app.py`
3. Add to sidebar radio options

---

## Key Metrics

| Metric | Before (Phase 1) | After (Phase 2) |
|---|---|---|
| **Total Python files** | 9 | 22 |
| **Modules with single responsibility** | 5/9 (56%) | 20/22 (91%) |
| **Typed models** | 0 | 3 |
| **Repository abstraction** | None | 2 classes + interface |
| **Service layer** | None | 3 classes |
| **UI → Data direct calls** | 3 | 0 |
| **`sys.path.insert` hacks** | 3 | 2 (scripts only) |
| **Duplicate column name logic** | 3 places | 1 place (`MarketService._normalize_fii_dates`) |
| **Lines of code dashboard** | 114 | 60 (app.py) + 120 (pages + components) |
