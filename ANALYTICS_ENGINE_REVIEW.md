# Analytics Engine Review — Phase 3

## Architecture

```
  Crisis Overview Page  │  Future Pages
         │              │
         ▼              │
  ┌─────────────────┐   │
  │ AnalyticsService │  │  ← @st.cache_data(ttl=300)
  │ (reusable)       │  │
  └──┬───┬───┬───┬──┘   │
     │   │   │   │      │
     ▼   ▼   ▼   ▼      │
  ┌──┐ ┌──┐ ┌──┐ ┌──┐  │
  │Mkt│ │Anl│ │CPI│ │FII│ │
  │Svc│ │Svc│ │   │   │  │
  └──┘ └──┘ └──┘ └──┘  │
```

The `AnalyticsService` is the single entry point for all analytical computations. It composes `MarketService` (macro data) and `AnalysisService` (oil analysis) internally — no page should ever call these directly for analytical purposes.

## Service Methods

### Public API

| Method | Returns | Cached | Description |
|---|---|---|---|
| `get_crisis_assessment()` | `CrisisAssessment` | ✅ 300s | Composite assessment combining all analytics |

### Internal Methods (marked `_` prefix)

| Method | Returns | Description |
|---|---|---|
| `_compute_oil_trend(df)` | `TrendResult` | 30-day Brent crude trend |
| `_compute_inr_trend(df)` | `TrendResult` | 30-day USD/INR trend |
| `_compute_inflation_trend(df)` | `TrendResult` | CPI trend over last 6 data points |
| `_compute_fii_trend(df)` | `TrendResult` | Latest FII net value |
| `_compute_data_freshness(macro, brent)` | `list[DataFreshness]` | Freshness for all datasets (stale > 90 days) |
| `_compute_risk_assessment(...)` | `RiskAssessment` | Weighted composite risk score |
| `_generate_insights(...)` | `list[Insight]` | Analytical observations from all data |
| `_generate_timeline(brent, macro, oil)` | `list[TimelineEvent]` | Chronological event list |
| `_generate_executive_summary(...)` | `str` | Natural-language summary |
| `_classify_trend(pct, threshold)` | `TrendDirection` | Stable / Rising / Falling classification |

## Models

### TrendResult
- `value`: Latest value
- `pct_change`: Percentage change over window
- `direction`: TrendDirection enum (Stable / Rising / Falling / Volatile)
- `days_covered`: Number of days in analysis window

### RiskAssessment
- `overall_score`: 0-100 weighted composite
- `oil_risk`, `currency_risk`, `inflation_risk`, `fii_risk`, `data_quality_risk`: Component scores 0-100
- `level`: RiskLevel enum (Low / Moderate / High / Severe / Critical)

### Insight
- `category`: "Oil" / "Currency" / "Inflation" / "FII" / "Data Quality"
- `message`: Human-readable analytical observation
- `severity`: "high" / "medium" / "low"
- `icon`: Emoji indicator

### TimelineEvent
- `date`, `title`, `description`, `event_type`: geopolitical / oil / currency / fii

### DataFreshness
- `dataset`, `last_date`, `days_since_update`, `is_stale`

## Scoring Methodology

### Risk Score (0-100)

Weighted composite of five component scores:

| Component | Weight | Basis |
|---|---|---|
| Oil Risk | 30% | Absolute % change in Brent over 30 days |
| Currency Risk | 25% | Absolute % change in USD/INR over 30 days |
| Inflation Risk | 20% | CPI trend direction and magnitude |
| FII Risk | 15% | Net FII outflow magnitude |
| Data Quality | 10% | Proportion of stale datasets |

**Score thresholds for components:**
- 0-20: Low (minor movements)
- 20-40: Moderate (notable but contained)
- 40-60: High (significant pressure)
- 60-80: Severe (extreme movements)
- 80-100: Critical (crisis-level)

**Overall risk levels:**
- 0-19: Low
- 20-39: Moderate
- 40-59: High
- 60-79: Severe
- 80-100: Critical

### Data Freshness
A dataset is marked **stale** if more than 90 days have passed since the last data point.

### Confidence Score
Derived from data freshness:
- **High**: No stale datasets
- **Medium**: <= 50% of datasets stale
- **Low**: > 50% of datasets stale

## Reusable Services

### Future Extension Points

The analytics engine is designed for the following extensions without modification to existing methods:

| Feature | Extension Point | What to Add |
|---|---|---|
| **Sector Heatmap** | New method `_compute_sector_risk()` | Add sector data source + repository |
| **Scenario Simulator** | New method `_simulate_scenario(params)` | Add forecasting model |
| **RAG / Ask the Analyst** | Consumes `CrisisAssessment` as context | Add LLM service that reads insights + timeline + summary |
| **Forecasting** | New methods `_forecast_oil()`, `_forecast_inr()` | Add time-series model |
| **SQL Persistence** | Repository swap | `CsvRepository` → `SqlRepository` |

### Design Decisions

1. **Single public method**: `get_crisis_assessment()` is the only public API. Pages call one method and get a complete `CrisisAssessment`. Future pages can consume the same assessment without recomputation.

2. **Caching at the service layer**: `@st.cache_data(ttl=300)` prevents recomputation within 5 minutes across all pages. Dashboard startup stays fast.

3. **Composition over inheritance**: `AnalyticsService` composes `MarketService` and `AnalysisService` rather than inheriting from them. This keeps each service independently testable.

4. **Data-driven insights**: All insight messages are generated from actual data values — no hardcoded text. The executive summary is assembled from available data points.

5. **Deterministic scoring**: The risk assessment is purely computational. Given the same input data, the scores are identical every time.

## Current Assessment (Live)

Based on the latest available data:
- **Risk Score**: 57/100 (High)
- **Oil Shock**: +8.30% since war start
- **INR Change**: +2.93% over 30 days
- **Data Freshness**: 4 sources tracked, CPI is stale
