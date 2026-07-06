RSS_FEEDS = [
    ("Reuters", "https://feeds.reuters.com/reuters/topNews"),
    ("BBC", "https://feeds.bbci.co.uk/news/world/rss.xml"),
    ("Al Jazeera", "https://www.aljazeera.com/xml/rss/all.xml"),
]

INDIAN_SOURCES = [
    ("Economic Times", "https://economictimes.indiatimes.com/topic/oil-prices/rss"),
    ("Mint", "https://www.livemint.com/rss/markets"),
]

FRED_SERIES = {
    "brent": "DCOILBRENTEU",
    "cpi": "INDCPIALLMINMEI",
}

YFINANCE_TICKERS = {
    "usd_inr": "INR=X",
}

NSE_FII_URL = "https://www.nseindia.com/api/fiidiiTradeReact"
NSE_HOME_URL = "https://www.nseindia.com"
