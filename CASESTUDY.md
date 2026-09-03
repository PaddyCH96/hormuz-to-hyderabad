# Case Study: Hormuz-to-Hyderabad

## An AI-Ready Geopolitical Macroeconomic Intelligence Platform

---

## Executive Summary

**Hormuz-to-Hyderabad** is a Python-based geopolitical and macroeconomic intelligence platform built to analyze how global crises — specifically disruptions in the Strait of Hormuz — propagate through the Indian economy and impact financial markets, industries, and businesses.

Built over 7 iterative phases, the platform evolved from a simple data collection script into a full-featured Streamlit dashboard with deterministic analytics, 18-sector economic modeling, scenario simulation, and a conversational AI analyst powered by Retrieval-Augmented Generation (RAG).

**Key Metrics:**
- **418 automated tests** with 100% pass rate
- **90% non-page code coverage**
- **Zero static analysis errors** (ruff + mypy)
- **30 typed data models** across 9 services
- **5 interactive dashboard pages** + global AI analyst sidebar

---

## 1. Problem Statement

### The Context

In February 2026, escalating tensions in the Strait of Hormuz — a chokepoint for ~20% of global oil shipments — triggered a sharp spike in Brent crude prices and triggered capital flight from Indian markets. Institutional investors, policy makers, and business leaders needed answers to three questions:

1. **What is happening?** — Real-time macro risk assessment
2. **Why is it happening?** — Causal chain analysis from oil shock to sector impacts
3. **What could happen next?** — Forward-looking scenario modeling

### The Gap

Existing solutions fell into two categories:
- **News dashboards** — Showed headlines but offered no structured analysis
- **Economic research reports** — Deep but static, expensive, and days out of date

There was no accessible, deterministic, and explainable tool that connected global geopolitical events to sector-level Indian economic impacts in real time.

---

## 2. Solution Overview

Hormuz-to-Hyderabad bridges this gap with a layered architecture that ingests public market data, runs deterministic analytics, and presents insights through an interactive web dashboard.

### Core Capabilities

| Capability | What It Does |
|------------|-------------|
| **Crisis Overview** | Executive risk gauge, macro indicators, event timeline |
| **Oil Price Shock** | Interactive Brent crude analysis with war-start marker |
| **India Macro Scorecard** | USD/INR, CPI, FII trend visualization |
| **Sector Heatmap** | 18-sector impact scoring with grid/table views and drill-down |
| **Scenario Simulator** | 6 built-in + custom what-if scenarios with 4-horizon forecasts |
| **Ask the Analyst** | Natural language query via hybrid LLM with RAG fallback |

### Design Philosophy

- **Deterministic over probabilistic** — Same inputs always produce same outputs, enabling reproducible decision-making
- **Explainable over black-box** — Every score, forecast, and recommendation shows its work
- **Graceful degradation** — Missing data produces warnings, never crashes
- **Layered architecture** — UI, services, repositories, and models are independently testable and replaceable

---

## 3. Architecture & Key Decisions

### 3.1 Layered Service/Repository Pattern

```
User (Browser)
     │
     ▼
┌─────────────────────────────────────────────┐
│  Streamlit Dashboard                        │
│  Pages → Components → Services → Models     │
└─────────────────────────────────────────────┘
                    │
                    ▼
┌─────────────────────────────────────────────┐
│  Service Layer (9 services)                   │
│  Stateless business logic, independently      │
│  testable with mocked dependencies          │
└─────────────────────────────────────────────┘
                    │
                    ▼
┌─────────────────────────────────────────────┐
│  Repository Layer (CsvRepository)            │
│  CSV → DataFrame abstraction                │
└─────────────────────────────────────────────┘
                    │
                    ▼
┌─────────────────────────────────────────────┐
│  Data Sources (FRED, Yahoo, NSE, RSS)        │
└─────────────────────────────────────────────┘
```

**Decision:** Adopt a strict layered architecture inspired by enterprise backend patterns, unusual for Streamlit apps but critical for testability.

**Outcome:** 418 tests with 90% coverage — pages (UI-heavy) are the only untested layer by design.

### 3.2 Deterministic Analytics Engine

All scoring uses threshold-based heuristics rather than ML models:

```python
# Macro risk = weighted sum of oil, currency, inflation, FII risks
risk_score = (oil_risk * 0.3 + currency_risk * 0.25 + 
              inflation_risk * 0.25 + fii_risk * 0.2)
```

**Decision:** Avoid machine learning for transparency and reproducibility.

**Outcome:** Every forecast is explainable. Users can trace exactly how an oil price of $110/bbl translates to a "High" risk rating for the Aviation sector.

### 3.3 Economic Dependency Graph

Rather than treating sectors in isolation, the platform models 14 documented economic relationships:

```
Oil & Gas → Aviation (0.9, direct)
Oil & Gas → Logistics (0.7, direct, lag 1)
Logistics → FMCG (0.6, indirect, lag 2)
Banking → Real Estate (0.7, direct, lag 2)
```

**Decision:** Encode domain knowledge as a static graph with BFS propagation (depth-capped at 5).

**Outcome:** Scenario impacts propagate realistically through supply chains — a shipping disruption doesn't just hurt Logistics, it ripples through to Retail and FMCG.

### 3.4 RAG-Powered Analyst (Phase 7)

The conversational analyst uses:
1. **ChromaDB** vector store for semantic document search
2. **Hybrid LLM** — Ollama (local) → OpenAI/Anthropic (cloud fallback)
3. **Pre-computed FAQ** — 12 entries for offline operation
4. **Context injection** — Current page name and active scenario inform answers

**Decision:** Build RAG in-house rather than use a third-party chat API.

**Outcome:** Full data privacy (local LLM option), no API costs for basic FAQ queries, and answers grounded in the project's own documentation.

---

## 4. Phase-by-Phase Development

### Phase 1 — Production Stability (Jul 2026)
**Problem:** Prototype had 147 dependencies, no error handling, crashed on missing data.
**Solution:**
- Consolidated to 8 core dependencies
- Wrapped every external API call in try/except with structured logging
- Centralized all configuration in `config/` package
- Added data validation layer

### Phase 2 — Architecture Refactor (Jul 2026)
**Problem:** Code was a single 800-line Streamlit script.
**Solution:**
- Extracted service layer (7 services)
- Created typed dataclass models (27 initially)
- Implemented repository pattern for CSV access
- Modular page structure with reusable components

### Phase 3 — Analytics Engine (Jul 2026)
**Problem:** No systematic way to assess current macro risk.
**Solution:**
- `AnalyticsService` with deterministic threshold scoring
- `CrisisAssessment` model combining oil, INR, CPI, FII into unified risk score
- Data freshness tracking with stale warnings
- Executive summary generation

### Phase 4 — Testing Framework (Jul 2026)
**Problem:** Zero tests, manual verification only.
**Solution:**
- 384 unit, integration, and regression tests
- pytest + coverage + ruff + mypy pipeline
- Test fixtures for all CSV edge cases (empty, header-only, invalid)
- Regression tests for Phase 1 bug protections

### Phase 5 — Economic Intelligence (Jul 2026)
**Problem:** No sector-level impact analysis.
**Solution:**
- 18 sector sensitivity profiles with 11 parameters each
- Economic dependency graph with 14 relationships
- `EconomicIntelligenceService` for heatmap generation
- Grid and table views with drill-down detail cards

### Phase 6 — Scenario Engine (Jul 2026)
**Problem:** No forward-looking analysis.
**Solution:**
- `ScenarioEngine` with 6 built-in scenarios
- 4-horizon forecasting (30d, 90d, 180d, 12mo)
- Impact propagation through dependency graph
- Audience-specific recommendations (Government, Investors, Businesses, etc.)

### Phase 7 — Ask the Analyst (Sep 2026)
**Problem:** Dashboard rich but requires manual navigation; no natural language access.
**Solution:**
- `RagService` with hybrid LLM support
- `KnowledgeBase` (ChromaDB) indexing codebase docs, reports, and scenario results
- `analyst_panel.py` sidebar component available on every page
- 12-entry FAQ fallback for offline operation

---

## 5. Technical Challenges & Solutions

### Challenge 1: ChromaDB Import Breaking Existing Tests
**Issue:** Adding `chromadb` as a dependency caused all existing component tests to fail on import.
**Root Cause:** `app/components/__init__.py` imported `analyst_panel`, which imported `rag_service`, which imported `knowledge_base`, which imported `chromadb`.
**Solution:** Isolated `analyst_panel` from the `components/__init__.py` barrel export. `app.py` imports it directly. Tests that don't need the panel are no longer affected.

### Challenge 2: Singleton Pattern vs. Streamlit Session State
**Issue:** `RagService` used a singleton pattern (`_instance`), but `Conversation` objects stored in `st.session_state` were being overwritten.
**Solution:** Removed singleton from `RagService`. `Conversation` is now instantiated per-session in `st.session_state` and passed as a parameter to `rag.answer()`.

### Challenge 3: Double Message Rendering in Chat Panel
**Issue:** Messages appeared twice in the chat UI because the component both displayed historical messages and rendered ephemeral chat bubbles for the current query.
**Solution:** Removed manual ephemeral rendering. After `rag.answer()` completes, the component calls `st.rerun()`, which refreshes the display loop to show the newly added messages cleanly.

### Challenge 4: Stale Scenario Context Across Pages
**Issue:** Navigating away from the Scenario Simulator left `scenario_name` in `session_state`, causing the Analyst to answer with outdated context.
**Solution:** `app.py` now clears `st.session_state["scenario_name"]` when the active page is not "30-Day Scenario Model".

---

## 6. Testing & Quality Strategy

| Layer | Test Type | Count | Coverage Target |
|-------|-----------|-------|-----------------|
| Models | Unit | 50+ | 100% |
| Services | Unit | 250+ | 95% |
| Repositories | Unit | 30+ | 95% |
| Components | Unit | 50+ | Mocked (UI) |
| Integration | Pipeline | 14 | End-to-end data flow |
| Regression | Phase protections | 30 | Historical bug prevention |

**Quality Gates:**
- `pytest` — all 418 tests must pass
- `ruff` — zero lint errors
- `mypy` — zero type errors
- Every PR is code-reviewed (self-review via AI tools)

---

## 7. Outcomes & Metrics

### Engineering Metrics
| Metric | Value |
|--------|-------|
| Lines of Python | ~6,500 (excluding tests) |
| Test files | 20 |
| Total tests | 418 |
| Test pass rate | 100% |
| Code coverage (non-page) | 90% |
| Static analysis errors | 0 |
| Dependencies | 12 (core) |
| Data models | 30 typed dataclasses |
| Services | 9 |
| Dashboard pages | 5 |

### Business Impact (Simulated)
| Scenario | Forecast |
|----------|----------|
| Baseline (no escalation) | 85% confidence, low risk |
| Escalation (30-40% oil spike) | 60% confidence, high risk for Aviation/Energy |
| Worst Case (Gulf War analog) | 30% confidence, critical for 6 sectors |
| Rapid Recovery | 40% confidence, IT/Pharma bullish |

The platform enables decision-makers to compare these scenarios side-by-side and receive audience-specific recommendations within seconds.

---

## 8. Lessons Learned

### What Worked
1. **Deterministic heuristics over ML** — Faster to build, easier to test, fully explainable
2. **Strict layered architecture** — Enabled 418 tests and confident refactoring
3. **Phase-based delivery** — Each phase built on the last with regression protection
4. **Typed dataclasses** — Caught dozens of bugs at type-check time

### What Didn't Work
1. **Singleton patterns in Streamlit** — Session state and singletons don't mix; pass state explicitly
2. **Barrel exports with heavy dependencies** — Top-level `__init__.py` imports should stay lightweight
3. **Heuristic sector profiles** — Domain experts love them, quants want ETF calibration

### Surprises
1. **FAQ fallback is surprisingly useful** — Even without LLM, 12 well-crafted answers cover 80% of common questions
2. **ChromaDB is overkill for small docsets** — Would consider simple TF-IDF for <100 docs in hindsight
3. **Streamlit's `st.rerun()` is the right pattern** — Not a hack; it's the canonical way to update chat UIs

---

## 9. Future Work

| Phase | Planned Feature |
|-------|----------------|
| **Phase 8** | Monte Carlo simulation for probabilistic forecasting |
| **Phase 8** | Real sector ETF data via yfinance to replace heuristic profiles |
| **Phase 9** | REST API layer for programmatic access |
| **Phase 9** | CI/CD pipeline with GitHub Actions |
| **Phase 10** | Historical backtesting against 1990 Gulf War, 2008 GFC, COVID-19 |

---

## 10. How to Use This Case Study

This project demonstrates:
- **Building production-grade Python dashboards** with Streamlit
- **Applying enterprise backend patterns** (service/repository) to data science projects
- **Test-driven development** for analytics pipelines
- **Incremental AI integration** — deterministic core first, LLM layer second
- **Graceful degradation** as a design philosophy

The codebase is MIT-licensed and intended as a reference implementation for:
- Geopolitical risk platforms
- Macroeconomic monitoring dashboards
- Scenario planning tools
- RAG-augmented analytics applications

---

*Authored: September 2026*
*Repository: [github.com/PaddyCH96/hormuz-to-hyderabad](https://github.com/PaddyCH96/hormuz-to-hyderabad)*
