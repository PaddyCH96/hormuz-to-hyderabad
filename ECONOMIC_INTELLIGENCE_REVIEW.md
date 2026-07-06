# Economic Intelligence Engine — Architecture Review

**Date**: 2026-07-06  
**Phase**: 5  
**Status**: Complete  

---

## 1. Engine Architecture

```
┌─────────────────────────────────────────────────────────┐
│                 EconomicIntelligenceService              │
│  Orchestrator — composes macro context with sector data │
│  Cached via @st.cache_data(ttl=300)                     │
├─────────────────────────────────────────────────────────┤
│  get_sector_heatmap(CrisisAssessment) → SectorHeatmap   │
└───────────────────────┬─────────────────────────────────┘
                        │
          ┌─────────────┴─────────────┐
          ▼                           ▼
┌──────────────────┐     ┌──────────────────────────┐
│ AnalyticsService  │     │   SectorImpactEngine      │
│ (existing, Phase 3) │     │   Pure calculation engine  │
│ Provides macro      │     │   Deterministic scoring    │
│ context (risk,      │     │   No page-specific logic   │
│ trends, freshness)  │     │                            │
└──────────────────┘     └──────────────────────────┘
                                  │
                                  ▼
                        ┌──────────────────┐
                        │ SectorSensitivity │
                        │ Configurable data │
                        │ 18 sector profiles│
                        └──────────────────┘
```

### Key Design Decisions

1. **AnalyticsService is consumed, not duplicated**: The engine takes a `CrisisAssessment` from AnalyticsService and uses its risk scores as macro baseline — it never recalculates oil risk, currency risk, etc.

2. **SectorImpactEngine is stateless and pure**: All scoring methods are deterministic functions of their inputs. No mutable state.

3. **SectorSensitivity profiles are data, not code**: The 18 profiles are dictionaries with numerical sensitivity weights. Adding a new sector requires only adding a new entry.

4. **Direction classification is independent of risk scoring**: A sector can have high risk (high macro sensitivity) while being bullish (benefiting from current trends), or bearish (harmed). These are separate axes.

---

## 2. Sector Model

### SectorImpact Dataclass

| Field | Type | Range | Description |
|-------|------|-------|-------------|
| `sector_name` | str | — | Human-readable name |
| `overall_score` | int | 0-100 | Composite risk score |
| `exposure` | ExposureLevel | enum | Low/Moderate/High/Critical |
| `direction` | ExpectedDirection | enum | Bullish/Neutral/Bearish |
| `confidence` | int | 0-100 | Data quality confidence |
| `oil_contribution` | float | ±100 | Oil macro contribution |
| `currency_contribution` | float | ±100 | Currency macro contribution |
| `inflation_contribution` | float | ±100 | Inflation contribution |
| `fii_contribution` | float | ±100 | FII contribution |
| `sector_specific_score` | float | 0-100 | Import/export/domestic factor |
| `key_drivers` | list[str] | — | Generated explanations |
| `primary_risks` | list[str] | — | Risk factors |
| `positive_opportunities` | list[str] | — | Opportunity factors |
| `short_term_outlook` | str | — | Near-term narrative |
| `medium_term_outlook` | str | — | Medium-term narrative |
| `explanation` | str | — | Full scoring explanation |

### SectorSensitivity Dataclass

| Field | Type | Range | Description |
|-------|------|-------|-------------|
| `oil_sensitivity` | float | 0.0-1.0 | How much oil affects this sector |
| `currency_sensitivity` | float | 0.0-1.0 | How much FX affects this sector |
| `inflation_sensitivity` | float | 0.0-1.0 | How much CPI affects this sector |
| `fii_sensitivity` | float | 0.0-1.0 | How much FII affects this sector |
| `oil_direction` | int | -1/0/1 | +1 = benefits from oil rise |
| `currency_direction` | int | -1/0/1 | +1 = benefits from INR depreciation |
| `inflation_direction` | int | -1/0/1 | +1 = benefits from inflation |
| `fii_direction` | int | -1/0/1 | +1 = benefits from FII inflows |
| `import_exposure` | float | 0.0-1.0 | Import dependency |
| `export_orientation` | float | 0.0-1.0 | Export focus |
| `domestic_demand_exposure` | float | 0.0-1.0 | Domestic market reliance |

---

## 3. Scoring Methodology

### Overall Score = Macro Baseline (40%) + Sector-Specific Factors (60%)

#### Macro Baseline Components

For each macro factor (oil, currency, inflation, FII):
```
raw_contribution = risk_component_score * sensitivity
risk_contribution = abs(raw_contribution)
```

The macro score is the sum of all raw contributions, clamped to [0, 100].

#### Sector-Specific Factors
```
score = min(1.0, import_exposure × 0.5 + domestic_demand × 0.3 - export_orientation × 0.3 × 0.3)
```
- Higher import exposure → higher risk
- Higher domestic demand → moderate risk
- Higher export orientation → slight risk reduction (diversification)

#### Direction Classification
```
net = Σ(-direction × raw_contribution) for each factor
    + sector_net (import/export/domestic adjustments)

if net > 15  → BEARISH
if net < -15 → BULLISH
else         → NEUTRAL
```

#### Confidence Score
```
stale_ratio = stale_count / total_datasets
0% stale    → 90 confidence
≤25% stale  → 70 confidence
≤50% stale  → 50 confidence
>50% stale  → 30 confidence
```

---

## 4. Risk Propagation

Macro-to-sector risk propagation is modeled through the sensitivity profiles:

```
Oil Price ↑ ──(0.9)──→ Aviation (cost+)
Oil Price ↑ ──(0.8)──→ Logistics (cost+) ──(0.4)──→ Retail (cost+)
Oil Price ↑ ──(0.8)──→ Energy (revenue+)
Oil Price ↑ ──(0.7)──→ Chemicals (cost+)
INR ↓ ──(0.9)──→ IT (export+)
INR ↓ ──(0.6)──→ Pharma (export+)
CPI ↑ ──(0.8)──→ Retail (demand-)
CPI ↑ ──(0.7)──→ FMCG (demand-)
FII outflow ──(0.8)──→ Banking (liquidity-)
FII outflow ──(0.6)──→ Real Estate (capital-)
```

### Economic Dependency Graph (second-order effects)

The `ECONOMIC_DEPENDENCIES` list models propagation paths:
- Direct: First-order macro impact (e.g., oil → aviation)
- Indirect: Propagated effects (e.g., logistics → retail)
- Feedback: Sector → Macro loops (for future use)

Each dependency has: source, target, type, strength (0-1), description, and lag_days.

---

## 5. 18 Sector Profiles

| Sector | Oil Sens. | FX Sens. | CPI Sens. | FII Sens. | Direction | Import | Export | Domestic |
|--------|-----------|----------|-----------|-----------|-----------|--------|--------|----------|
| Information Technology | 0.2 | 0.9 | 0.3 | 0.5 | FX+1 | 0.2 | 0.8 | 0.3 |
| Banking & Financial | 0.3 | 0.4 | 0.6 | 0.8 | All-1 | 0.1 | 0.1 | 0.7 |
| Energy | 1.0 | 0.3 | 0.2 | 0.3 | Oil+1 | 0.2 | 0.1 | 0.8 |
| Oil & Gas | 1.0 | 0.2 | 0.2 | 0.2 | Oil+1, FX+1, CPI+1 | 0.3 | 0.3 | 0.7 |
| Aviation | 1.0 | 0.6 | 0.4 | 0.2 | All-1 | 0.5 | 0.1 | 0.6 |
| Logistics & Shipping | 0.9 | 0.5 | 0.3 | 0.2 | All-1 | 0.4 | 0.3 | 0.6 |
| Manufacturing | 0.5 | 0.5 | 0.5 | 0.3 | All-1 | 0.5 | 0.4 | 0.5 |
| Automotive | 0.6 | 0.4 | 0.6 | 0.4 | All-1 | 0.4 | 0.3 | 0.6 |
| Pharmaceuticals | 0.2 | 0.6 | 0.2 | 0.2 | FX+1 | 0.3 | 0.6 | 0.4 |
| Healthcare | 0.2 | 0.3 | 0.3 | 0.2 | All-1 | 0.2 | 0.1 | 0.8 |
| FMCG | 0.3 | 0.2 | 0.7 | 0.2 | All-1 | 0.2 | 0.1 | 0.9 |
| Retail | 0.3 | 0.3 | 0.8 | 0.3 | All-1 | 0.3 | 0.0 | 1.0 |
| Infrastructure | 0.4 | 0.3 | 0.4 | 0.6 | All-1 | 0.3 | 0.0 | 0.7 |
| Chemicals | 0.7 | 0.4 | 0.3 | 0.2 | All-1 | 0.6 | 0.5 | 0.4 |
| Metals & Mining | 0.5 | 0.3 | 0.3 | 0.3 | FX+1, CPI+1 | 0.2 | 0.4 | 0.6 |
| Real Estate | 0.2 | 0.5 | 0.6 | 0.6 | All-1 | 0.1 | 0.0 | 0.8 |
| Telecom | 0.3 | 0.3 | 0.3 | 0.2 | All-1 | 0.3 | 0.2 | 0.7 |
| Agriculture | 0.5 | 0.3 | 0.6 | 0.1 | All-1 | 0.2 | 0.2 | 0.8 |

---

## 6. Extensibility

### Adding New Sectors
Add a new `SectorSensitivity` entry to `SECTOR_PROFILES` dict. No code changes needed.

### Adding New Macro Factors
1. Add field to `SectorSensitivity` (sensitivity + direction)
2. Add calculation in `SectorImpactEngine.compute_sector()`
3. Update `_classify_direction()` to include new factor

### Future Integration Points

| Phase | Integration | Consumer |
|-------|------------|----------|
| Scenario Simulator (P6) | Modify macro scores → regenerate sector impacts | Same engine, different inputs |
| Ask the Analyst (P6) | Query sector scores + explanations + dependencies | RAG context |
| SQL Persistence (future) | Store SectorHeatmap, SectorImpact as DB rows | One-time migration |
| ML Models (future) | Replace sensitivity profiles with trained weights | Same interface |

---

## 7. Data-Driven vs. Heuristic Assumptions

### Data-Driven
- Macro risk scores from AnalyticsService (oil, currency, inflation, FII)
- Data freshness/lag from actual CSV timestamps
- Confidence score from stale dataset ratio

### Heuristic Assumptions
- Sensitivity profile values (oil_sensitivity, etc.) are domain estimates
- Import/export/domestic exposure values are general estimates
- Direction classification thresholds (±15) are heuristic
- Weighting (40% macro / 60% sector-specific) is heuristic
- Opportunity and risk text templates are rule-based

These assumptions are documented here so future phases can refine them with real sector data.

---

## 8. Current Limitations

1. **No real sector ETF data**: Sensitivity profiles are estimates. Real data would come from yfinance sector ETF prices.
2. **Static dependency graph**: Economic dependencies are hardcoded. Could be data-driven with proper input-output tables.
3. **No time-series sector analysis**: Only current snapshot. Historical trend analysis would strengthen signals.
4. **No second-order propagation**: Indirect dependencies (e.g., oil→logistics→retail) are declared but not yet computed as propagated scores.
