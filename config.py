"""
BLP<GO — Configuration
Bloomberg-style Terminal Dashboard
"""
import os

# ── Watchlist ──────────────────────────────────────────────────────────────
WATCHLIST = ["AAPL", "NVDA", "MSFT", "GOOGL", "AMZN", "TSLA", "META", "JPM"]

# ── Indices ────────────────────────────────────────────────────────────────
INDICES = {
    "S&P 500": "^GSPC",
    "DOW":     "^DJI",
    "NASDAQ":  "^IXIC",
    "VIX":     "^VIX",
}

# ── FX Pairs ───────────────────────────────────────────────────────────────
FX_PAIRS = {
    "EUR/USD": "EURUSD=X",
    "GBP/USD": "GBPUSD=X",
    "USD/JPY": "JPY=X",
    "USD/CHF": "CHF=X",
}

# ── Commodities ────────────────────────────────────────────────────────────
COMMODITIES = {
    "Gold":   "GC=F",
    "Oil":    "CL=F",
    "Silver": "SI=F",
}

# ── Crypto ─────────────────────────────────────────────────────────────────
CRYPTO = {
    "BTC": "BTC-USD",
    "ETH": "ETH-USD",
}

# ── Portfolio (edit to match your holdings) ────────────────────────────────
# Format: symbol -> {shares, avg_cost (USD)}
PORTFOLIO = {
    "AAPL": {"shares": 100, "avg_cost": 150.00},
    "NVDA": {"shares": 50,  "avg_cost": 600.00},
    "TSLA": {"shares": 75,  "avg_cost": 250.00},
    "MSFT": {"shares": 30,  "avg_cost": 380.00},
    "GOOGL": {"shares": 20, "avg_cost": 140.00},
}

# ── Refresh ────────────────────────────────────────────────────────────────
REFRESH_INTERVAL = 30       # seconds between market data updates
NEWS_CACHE_TTL   = 300      # seconds to cache news (5 min)
ANALYSIS_CACHE_TTL = 60     # seconds to cache AI analysis

# ── Claude API ─────────────────────────────────────────────────────────────
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
ANALYSIS_MODEL    = "claude-haiku-4-5-20251001"   # fast + cheap for frequent calls

# ── News RSS Feeds ─────────────────────────────────────────────────────────
NEWS_FEEDS = [
    "https://feeds.finance.yahoo.com/rss/2.0/headline?s=AAPL&region=US&lang=en-US",
    "https://news.google.com/rss/search?q=stock+market+finance&hl=en-US&gl=US&ceid=US:en",
    "https://feeds.reuters.com/reuters/businessNews",
]
MAX_NEWS_ITEMS = 6

# ── UI Settings ────────────────────────────────────────────────────────────
TERMINAL_TITLE  = "BLOOMBERG TERMINAL  |  BLP<GO"
COLOR_UP        = "bold green"
COLOR_DOWN      = "bold red"
COLOR_NEUTRAL   = "bold yellow"
COLOR_HEADER    = "bold white on navy_blue"
COLOR_ACCENT    = "bright_cyan"
COLOR_DIM       = "dim white"
