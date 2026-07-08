---
focus: tech
date: 2026-07-08
---

# External Integrations: Hormuz-to-Hyderabad

## Data Sources

### FRED API (fredapi)
- **Purpose**: Brent crude oil prices and CPI inflation data
- **Endpoint**: `fredapi.Fred(api_key=FRED_API_KEY)`
- **Series used**: `BRENT_CRUDE_SERIES` (Brent), `CPI_SERIES` (CPI)
- **Authentication**: API key from `.env` (`FRED_API_KEY`)
- **Error handling**: catched with `try/except ApiException` + `logger.error()`; missing key is fatal on import
- **Failure mode**: `CollectionService` logs error and continues with stale data

### Yahoo Finance (yfinance)
- **Purpose**: USD/INR exchange rate data
- **Ticker**: `USDINR=X`
- **Authentication**: None (public)
- **Error handling**: catched with `try/except` + `logger.error()`
- **Failure mode**: `CollectionService` logs error and continues

### NSE (National Stock Exchange)
- **Purpose**: FII (Foreign Institutional Investor) flow data
- **Endpoint**: `https://www.nseindia.com/api/fii-dii-trade` (undocumented)
- **Authentication**: None (public, but requires browser-like User-Agent)
- **Error handling**: catched with `try/except` + `logger.error()` + fallback empty DataFrame
- **Failure mode**: `CollectionService` returns empty FII data with warning
- **Risk**: Undocumented endpoint; subject to change without notice. Mitigated by timeout + error handling.

### RSS News Feeds (feedparser)
- **Purpose**: News headlines for geopolitical context
- **Feeds**: 2 RSS feeds from `config/sources.py` (RT news, one other)
- **Authentication**: None (public)
- **Error handling**: catched with `try/except` + `logger.error()`
- **Failure mode**: Returns empty news list

## No Other External Services

The application has no:
- Authentication/authorization providers
- Database connections
- Message queues
- Webhook receivers
- Analytics/tracking services
- Cloud storage buckets
- Email/SMS services
- Third-party APIs beyond the 4 data sources above

## Security Surface

- FRED API key is the only credential; loaded from `.env` at runtime
- All other sources are public/unauthenticated
- No user authentication — the dashboard is designed for internal use
- No PII collected or stored
