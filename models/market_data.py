"""
Market data models — typed dataclasses for all price objects.
"""
from dataclasses import dataclass, field
from typing import Optional
from datetime import datetime


@dataclass
class Quote:
    """Single equity quote."""
    symbol: str
    price: float
    change: float          # absolute $ change
    pct_change: float      # percentage change (e.g. 1.5 = 1.5%)
    volume: int = 0
    market_cap: Optional[float] = None
    pe_ratio: Optional[float] = None

    @property
    def direction(self) -> str:
        if self.pct_change > 0:
            return "up"
        elif self.pct_change < 0:
            return "down"
        return "flat"


@dataclass
class IndexQuote:
    """Stock market index (S&P 500, DOW, etc.)."""
    name: str
    ticker: str
    value: float
    change: float
    pct_change: float


@dataclass
class FXRate:
    """Foreign exchange rate pair."""
    pair: str              # e.g. "EUR/USD"
    rate: float
    change: float
    pct_change: float


@dataclass
class CommodityQuote:
    """Commodity price (Gold, Oil, etc.)."""
    name: str
    price: float
    change: float
    pct_change: float
    unit: str = "USD/oz"   # override for oil (USD/bbl)


@dataclass
class CryptoQuote:
    """Cryptocurrency price."""
    symbol: str
    price: float
    change: float
    pct_change: float


@dataclass
class MarketSnapshot:
    """Complete market state at a point in time."""
    timestamp: datetime
    indices: list[IndexQuote] = field(default_factory=list)
    watchlist: list[Quote] = field(default_factory=list)
    fx_rates: list[FXRate] = field(default_factory=list)
    commodities: list[CommodityQuote] = field(default_factory=list)
    crypto: list[CryptoQuote] = field(default_factory=list)
    is_market_open: bool = True
    error: Optional[str] = None
