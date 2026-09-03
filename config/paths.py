import pathlib

PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent

DATA_DIR = PROJECT_ROOT / "data"
VISUALS_DIR = PROJECT_ROOT / "visuals"

BRENT_CSV = DATA_DIR / "brent_crude.csv"
USD_INR_CSV = DATA_DIR / "usd_inr.csv"
CPI_CSV = DATA_DIR / "india_cpi.csv"
FII_CSV = DATA_DIR / "fii_flows.csv"
NEWS_CSV = DATA_DIR / "news_headlines.csv"

BRENT_CHART = VISUALS_DIR / "brent_shock.html"

CHROMA_DIR = DATA_DIR / "chroma"
KNOWLEDGE_BASE_DIR = DATA_DIR / "knowledge_base"
