# Scenario Intelligence Engine Review

**Date:** 2026-07-06
**Version:** Phase 6

---

## Architecture

```
User Input (ScenarioInput / Builtin Scenario)
    │
    ▼
ScenarioEngine.run_scenario()
    │
    ├── _compute_macro_risk()        → Convert inputs to RiskAssessment
    ├── _compute_horizon_multipliers() → Time-dependent risk evolution
    ├── _compute_forecasts()         → 4 horizons (30/90/180/365 days)
    ├── _compute_sector_forecasts()  → SectorImpactEngine for modified risk
    ├── _propagate_impacts()         → Cascading through dependency graph
    ├── _compute_economic_stability() → Overall stability classification
    └── _compute_confidence()        → Data quality + scenario extremity penalties
    │
    ▼
ScenarioResult
    ├── forecasts: list[ForecastPoint]
    ├── sector_forecasts: list[SectorForecast]
    ├── propagation: ImpactPropagationResult
    ├── economic_stability: str
    └── overall_confidence: int
```

The engine consumes `AnalyticsService` and `SectorImpactEngine` — no duplicated calculations. Future AI components (RAG, Ask the Analyst) should consume `ScenarioEngine` directly.

## Propagation Model

### Dependency Graph
The engine extends the existing 11-relationship `ECONOMIC_DEPENDENCIES` list. Propagation starts from root sectors (Oil & Gas, Energy, Logistics & Shipping, Manufacturing, Chemicals) when their triggers are activated by high input values:

- `oil_price > 90` → activates Oil & Gas, Energy roots
- `shipping_disruption > 0.3` → activates Logistics & Shipping root
- `supply_chain_severity > 0.3` → activates Manufacturing, Chemicals roots

### Propagation Rules
1. **Depth-limited BFS**: Maximum 5 levels deep to prevent infinite propagation
2. **Cycle prevention**: `path` tracking prevents revisiting nodes
3. **Strength decay**: Indirect dependencies multiply strength by 0.6; feedback by 0.3
4. **Disruption scaling**: Final propagation = `strength × 100 × max(shipping, supply_chain)`

### Example Chain
```
Oil & Gas (oil=110)
    │ direct 0.9 → Aviation (propagated=63.0)
    │ direct 0.8 → Logistics & Shipping (propagated=56.0)
    │   │ indirect 0.4 → Retail (propagated=22.4)
    │   │ indirect 0.4 → FMCG (propagated=22.4)
    │ direct 0.7 → Chemicals (propagated=49.0)
    │ direct 0.6 → Manufacturing (propagated=42.0)
    │   │ indirect 0.5 → Automotive (propagated=21.0)
Energy (oil=110)
    │ indirect 0.5 → Manufacturing (propagated=35.0)
```

## Forecast Methodology

### Horizon Multipliers
Each time horizon applies component-specific multipliers to account for how risks evolve:

| Component | 30D | 90D | 180D | 12M |
|-----------|-----|-----|------|-----|
| Oil | 0.6-0.9 | 0.4-0.95 | 0.3-0.9 | 0.2-0.8 |
| Currency | 0.5-0.85 | 0.35-0.9 | 0.25-0.85 | 0.15-0.75 |
| Inflation | 0.3-0.6 | 0.5-0.85 | 0.6-0.9 | 0.7-0.95 |
| FII | 0.7-0.9 | 0.5-0.85 | 0.35-0.8 | 0.2-0.7 |
| Stability | 0.75-0.85 | 0.6-0.7 | 0.5-0.55 | 0.35-0.5 |

Multiplier ranges depend on scenario type:
- **Worsening** (oil>100, INR>90, inflation>6, FII<-2000): Higher multipliers
- **Recovery** (oil<80, INR<84, inflation<4, FII>0): Lower multipliers
- **Prolonged war** (duration>365): Sustained high multipliers at 180D and 12M

### Risk Scoring
The engine converts `ScenarioInput` values to risk scores using the same threshold logic as `AnalyticsService`:

| Component | Thresholds |
|-----------|-----------|
| Oil Price | $120+→90, $100+→75, $85+→55, $70+→35, <70→15 |
| USD/INR | 100+→90, 90+→70, 85+→50, 82+→30, <82→15 |
| Inflation | 10%+→85, 6%+→65, 4%+→45, <4%→20 |
| FII Flow | <-4000→90, <-2000→70, <-1000→55, <0→40, >0→20 |

Overall risk = oil×0.30 + currency×0.25 + inflation×0.20 + FII×0.15

### Economic Stability
| Score Range | Classification |
|-------------|---------------|
| ≥75 | Critical |
| 55-74 | Unstable |
| 35-54 | Strained |
| <35 | Stable |

Sector composition can downgrade stability: if >50% of sectors score ≥50, stability drops to "Strained."

## Assumptions

1. **Sensitivity profiles are stable**: Sector sensitivity coefficients don't change during a scenario (no second-order adaptation)
2. **Linear interpolation**: Risk scores interpolate linearly between thresholds
3. **No feedback loops**: Economic dependencies are directional (source→target) with no target→source effects
4. **Deterministic**: Same inputs always produce same outputs — no stochastic elements
5. **Data freshness is constant**: Stale data penalties don't vary across forecast horizons
6. **War duration is linear**: No modeling of phase transitions (intensity spikes, lulls, etc.)
7. **Relationship independence**: Propagation chains don't compound or interact

## Confidence Model

Confidence starts at 85% base and applies penalties:

```
confidence = 85
    - (stale_count / total_datasets) × 30       # Data quality penalty
    - 10 if war_duration > 365                   # Long duration uncertainty
    - 5  if oil > 120 or oil < 60                # Extreme oil prices
    - 5  if usd_inr > 95                          # Extreme currency
    - 5  if shipping_disruption > 0.8             # Extreme disruption
    - 5  if supply_chain_severity > 0.8           # Extreme severity
confidence = max(10, confidence)                  # Floor at 10%
```

## Built-in Scenarios

| Scenario | Confidence | Key Assumptions |
|----------|-----------|-----------------|
| Baseline | 85% | Current trajectory, no major change |
| Escalation | 60% | Broader blockade, oil $110, INR 92 |
| Worst Case | 30% | Full blockade, oil $140, INR 105 |
| Rapid Recovery | 40% | Ceasefire 60 days, oil $78, INR 82.5 |
| Supply Chain Recovery | 55% | Alternate routes, oil $92, INR 87 |
| Global Recession | 35% | Demand destruction, oil $65, INR 97 |

## Extensibility

### Future AI Integration Points
- **Ask the Analyst (RAG)**: Query `ScenarioResult` explanations, propagation chains, and generate natural language scenario summaries
- **Machine Learning**: Replace `_compute_macro_risk` thresholds with ML-predicted risk scores; replace sensitivity profiles with learned coefficients
- **Historical Replay**: `ScenarioEngine.run_scenario()` accepts any `ScenarioInput` — historical inputs can regenerate past scenarios
- **Monte Carlo**: Call `run_scenario()` with sampled inputs to generate confidence distributions
- **SQL Persistence**: `ScenarioResult` and `ScenarioComparison` are dataclass models — serializable to any storage

### No Duplicated Calculations
- `ScenarioEngine` uses `AnalyticsService` for current state and `SectorImpactEngine` for sector scoring
- No copy of `SECTOR_PROFILES` or `ECONOMIC_DEPENDENCIES`
- `compare_scenarios()` is a pure function of two `ScenarioResult` objects — no recalculation

## Current Limitations

1. **No stochastic modeling**: All forecasts are deterministic point estimates — no probability distributions
2. **Static propagation graph**: Economic dependencies are hardcoded and don't adapt to scenario conditions
3. **No second-order effects**: Propagation doesn't consider feedback loops or adaptive responses
4. **Simplified inflation model**: Inflation impact uses a single composite rate rather than component analysis
5. **Linear decay**: Horizon multipliers use fixed values rather than time-series modeling
6. **War duration as scalar**: No phase modeling for conflict evolution (intensity cycles, de-escalation triggers)
7. **No real-time data**: Forecasts are based on the snapshot at generation time — no live market feed
