from app.models.analyst import FAQEntry

FAQ_ENTRIES: list[FAQEntry] = [
    FAQEntry(
        question="How are scenario forecasts calculated?",
        answer=(
            "Forecasts use a deterministic heuristic model across 4 time horizons: 30 Days, 90 Days, 180 Days, and 12 Months. "
            "The ScenarioEngine takes your inputs (oil price, USD/INR, inflation, FII flow, war duration, shipping disruption, supply chain severity) "
            "and applies the same threshold-scoring logic as the AnalyticsService. "
            "Horizon multipliers then evolve each risk component differently — oil impact peaks early then decays with adaptation; "
            "inflation builds over time (lagged pass-through); currency moderates with RBI intervention; FII impact spikes early then stabilizes. "
            "The 30-Day forecast uses 70-90% of initial impact, medium-term (90d) includes adaptation effects, "
            "180-Day captures structural adjustments, and 12-Month reflects normalization or entrenchment."
        ),
        category="methodology",
        tags=["forecast", "scenario", "calculation", "time horizon", "multipliers"],
    ),
    FAQEntry(
        question="What do the time horizons mean?",
        answer=(
            "• 30 Days — Near-term projections (70-90% of initial impact, observed data marker). "
            "• 90 Days — Medium-term with adaptation effects. "
            "• 180 Days — Long-term with structural adjustments. "
            "• 12 Months — Extended outlook with normalization or entrenchment of impacts."
        ),
        category="methodology",
        tags=["horizon", "30 days", "90 days", "180 days", "12 months", "forecast"],
    ),
    FAQEntry(
        question="What are the 18 sectors and how are they scored?",
        answer=(
            "The 18 sectors are: IT, Banking, Energy, Oil & Gas, Aviation, Logistics, Manufacturing, Automotive, "
            "Pharma, Healthcare, FMCG, Retail, Infrastructure, Chemicals, Metals & Mining, Real Estate, Telecom, Agriculture. "
            "Each sector has a sensitivity profile with 11 parameters covering oil sensitivity, currency sensitivity, "
            "inflation sensitivity, FII sensitivity, import dependence, domestic exposure, and export exposure. "
            "Scoring uses a formula of macro_score (40% weight) + sector_score (60% weight), where macro_score "
            "is the sum of absolute risk component × sensitivity, and sector_score reflects import/domestic/export mix. "
            "Direction (bullish/bearish/neutral) is derived independently from risk."
        ),
        category="sector",
        tags=["sectors", "scoring", "sensitivity", "18 sectors", "profiles"],
    ),
    FAQEntry(
        question="How does impact propagation through the economic dependency graph work?",
        answer=(
            "The ScenarioEngine uses BFS (breadth-first search) to propagate impacts through the ECONOMIC_DEPENDENCIES graph. "
            "There are 14 documented relationships including Oil & Gas → Aviation (strength 0.9, direct), "
            "Oil & Gas → Logistics (0.7, direct), Banking → Real Estate (0.7, direct), Logistics → FMCG (0.6, indirect), and others. "
            "Propagation depth is capped at 5 to prevent runaway cascades. "
            "Path tracking prevents cycles. The propagation result shows chains of sector-to-sector impact with "
            "strength, depth, and narrative description of why the connection exists."
        ),
        category="methodology",
        tags=["propagation", "dependency graph", "BFS", "economic dependencies", "chains"],
    ),
    FAQEntry(
        question="What economic dependencies exist in the model?",
        answer=(
            "The 14 documented economic dependencies are: "
            "Oil & Gas → Aviation (0.9, direct), "
            "Oil & Gas → Logistics (0.7, direct, lag 1), "
            "Oil & Gas → Manufacturing (0.6, direct, lag 2), "
            "Oil & Gas → Chemicals (0.8, direct, lag 1), "
            "Oil & Gas → Agriculture (0.5, direct, lag 2), "
            "Oil & Gas → Automotive (0.4, direct, lag 1), "
            "Energy → Manufacturing (0.8, direct, lag 1), "
            "Energy → IT (0.3, direct, lag 1), "
            "Logistics → Retail (0.5, indirect, lag 2), "
            "Logistics → FMCG (0.6, indirect, lag 2), "
            "Banking → Real Estate (0.7, direct, lag 2), "
            "Banking → Automotive (0.4, indirect, lag 2), "
            "Manufacturing → Automotive (0.5, indirect, lag 1), "
            "Manufacturing → Chemicals (0.3, indirect, lag 1). "
            "Lag represents the number of days before the impact materializes."
        ),
        category="sector",
        tags=["dependencies", "relationships", "graph", "propagation"],
    ),
    FAQEntry(
        question="What are the confidence levels on built-in scenarios?",
        answer=(
            "Confidence measures how much to trust a projection based on data freshness and scenario extremity — "
            "it's orthogonal to risk (high risk can have low or high confidence). "
            "Baseline: 85% (conservative extrapolation, no policy change), "
            "Escalation: 60% (historical patterns suggest 30-40% oil spikes and capital flight), "
            "Worst Case: 30% (extreme but plausible tail risk, 1973/1990 Gulf War analogs), "
            "Rapid Recovery: 40% (diplomatic precedent exists but confidence recovery takes longer), "
            "Supply Chain Recovery: 55% (India has invested in alternate corridors), "
            "Global Recession: 35% (2008 GFC and COVID-19 analogs)."
        ),
        category="scenario",
        tags=["confidence", "built-in scenarios", "assumptions", "risk levels"],
    ),
    FAQEntry(
        question="How does the recommendation engine work?",
        answer=(
            "Recommendations are generated programmatically from scenario inputs and results — not hardcoded. "
            "Thresholds trigger specific handlers per audience (Government, Businesses, Investors, Supply Chain, Importers, Exporters, Consumers). "
            "For example, oil > 100 triggers SPR release and fuel tax cut recommendations for Government. "
            "Each recommendation includes a title, message, priority (High/Medium/Low), rationale citing historical precedent, "
            "and optional sector focus. Rationales reference events like the 1973 oil crisis, 2021 Suez Canal blockage, "
            "1990 Gulf War, or 2008 GFC to give decision-makers concrete reference points."
        ),
        category="methodology",
        tags=["recommendations", "audience", "handlers", "rationale", "priority"],
    ),
    FAQEntry(
        question="How do I run the Scenario Simulator?",
        answer=(
            "1. Navigate to the '30-Day Scenario Model' page from the sidebar. "
            "2. Choose between Built-in Scenarios (predefined configurations) or Custom Scenario (adjust your own parameters). "
            "3. For built-in: click 'Run [Scenario Name]' on any of the 6 cards. "
            "4. For custom: adjust the sliders (oil price, USD/INR, inflation, FII flow, war duration, shipping disruption, supply chain severity) "
            "and click 'Run Simulation'. "
            "5. View forecast table, sector comparison, propagation chains, and recommendations below. "
            "6. Use 'Compare Scenarios' tab to compare any two built-in scenarios side by side."
        ),
        category="navigation",
        tags=["how to use", "scenario simulator", "run", "built-in", "custom"],
    ),
    FAQEntry(
        question="How do I interpret the risk gauge?",
        answer=(
            "The risk gauge on the Crisis Overview page shows an overall macro risk score of 0-100, "
            "broken down into Oil Risk, Currency Risk, Inflation Risk, and FII Risk components. "
            "Risk levels: 0-30 (Low, green), 31-60 (Medium, yellow), 61-80 (High, orange), 81-100 (Critical, red). "
            "The score is computed from the latest Brent crude, USD/INR, CPI, and FII flow data using threshold-based "
            "scoring consistent with the ScenarioEngine's macro risk calculation. "
            "Data freshness is shown — metrics older than 90 days are marked stale and should be refreshed."
        ),
        category="navigation",
        tags=["risk gauge", "crisis overview", "risk score", "interpretation", "data freshness"],
    ),
    FAQEntry(
        question="How do I use the Sector Heatmap?",
        answer=(
            "The Sector Heatmap page shows all 18 sectors scored and color-coded by risk level. "
            "Use the view toggle (Grid/Table) to switch between visualization modes. "
            "Click any sector tile for detailed breakdown including: overall score, direction (bullish/bearish/neutral), "
            "confidence, key drivers, risks, opportunities, and short/medium-term outlook. "
            "The heatmap uses a 40% macro score + 60% sector-specific formula. "
            "Economic dependency chains are shown — hover to see how impacts propagate from Oil & Gas through Logistics, "
            "Manufacturing, Retail, and FMCG."
        ),
        category="navigation",
        tags=["sector heatmap", "grid", "table", "sector detail", "drivers", "outlook"],
    ),
    FAQEntry(
        question="Why are sector sensitivity profiles heuristic?",
        answer=(
            "The 18 sector sensitivity profiles are calibrated from domain knowledge and economic reasoning, "
            "not from real-world sector ETF data or I/O tables. This is a known limitation (marked in Phase 5 completion report). "
            "The profiles reflect general economic relationships (e.g., Aviation is highly sensitive to oil prices because jet fuel "
            "is a major cost center; IT is bullish during rupee depreciation because earnings are in dollars). "
            "Phase 9 (Real Sector ETF Data) is planned to replace heuristic profiles with yfinance-derived sector index data "
            "for more accurate real-world calibration."
        ),
        category="methodology",
        tags=["heuristic", "sensitivity profiles", "limitation", "calibration", "ETF data"],
    ),
    FAQEntry(
        question="How is data collected and how fresh is it?",
        answer=(
            "Data is collected from 4 sources: "
            "FRED API (Brent crude prices and CPI inflation), "
            "Yahoo Finance (USD/INR exchange rate), "
            "NSE India (FII net flows), "
            "RSS feeds (news headlines). "
            "Run `python scripts/collect_data.py` to refresh all data. "
            "Each data source is shown with its last update date — metrics older than 90 days are marked stale. "
            "The CollectionService handles failures gracefully, logging errors and continuing with available data. "
            "If a source fails, its component of the risk score is still computed from available data."
        ),
        category="navigation",
        tags=["data collection", "freshness", "FRED", "Yahoo Finance", "NSE", "RSS"],
    ),
]
