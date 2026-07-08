---
focus: concerns
date: 2026-07-08
---

# Technical Debt & Concerns: Hormuz-to-Hyderabad

## Known Issues

| Priority | Item | Effort | Notes |
|----------|------|--------|-------|
| Medium | FRED API key rotation (`ea3d7685...`) | 5 min | Must rotate before public deployment |
| Medium | No CI/CD pipeline | 1 hr | Suite is CI-ready; needs GitHub Actions workflow |
| Medium | Stale data (CPI 492d stale) | 2 min | Run `collect_data.py` before deployment |
| Low | Heuristic sensitivity profiles | — | Not calibrated against real sector ETF data |
| Low | Deterministic point estimates | — | No probabilistic or Monte Carlo modeling |
| Low | Static dependency graph | — | Economic relationships don't adapt to scenario conditions |
| Low | NSE API fragility | — | Undocumented endpoints; timeouts mitigate crash risk |
| Low | Streamlit page integration tests | 2 hrs | Component logic tested; full page render requires runtime |

## Security Concerns

- **FRED API key**: Required for data collection; loaded from `.env` at runtime; gitignored
- **No user authentication**: Dashboard is internal-use only
- **No PII**: None stored or processed
- **No database**: No SQL injection surface

## Performance Considerations

- Suite runs in 7.27s; no performance regressions
- `@st.cache_data(ttl=300)` prevents recomputation
- No O(n²) algorithms detected
- Largest service: `ScenarioEngine` (326 statements, 98% coverage)

## Extensibility Gates

- **RAG-ready**: `ScenarioResult` models can be consumed by LLM QA pipeline
- **SQL-ready**: Repository pattern with abstract base class
- **ML-ready**: Stateless engines can be replaced with model-based implementations
- **CI-ready**: `coverage run -m pytest` exits 0

## Unimplemented Features (from FINAL_PROJECT_SUMMARY.md)

| Phase | Feature | Status |
|-------|---------|--------|
| 7 | Ask the Analyst (RAG) | Pending |
| 8 | Monte Carlo Simulation | Pending |
| 9 | Real Sector ETF Data | Pending |
| 10 | SQL Persistence | Pending |
| 11 | Historical Replay | Pending |
| 12 | CI/CD & Deployment | Pending |
