"""
Agent 2 — Market Data Agent
Fetches real-time prices for indices, equities, FX, commodities, and crypto
using yfinance. Implements a simple in-memory cache to avoid hammering the API.
"""
import time
import logging
from datetime import datetime, timezone
from typing import Optional

import yfinance as yf

from config import (
    WATCHLIST, INDICES, FX_PAIRS, COMMODITIES, CRYPTO, REFRESH_INTERVAL
)
from models import (
    MarketSnapshot, IndexQuote, Quote, FXRate, CommodityQuote, CryptoQuote
)

log = logging.getLogger(__name__)


def _safe_float(val, default: float = 0.0) -> float:
    try:
        f = float(val)
        return f if f == f else default   # NaN check
    except (TypeError, ValueError):
        return default


def _fetch_ticker(symbol: str) -> Optional[dict]:
    """Fetch fast_info + info for a single ticker. Returns raw dict or None."""
    try:
        t = yf.Ticker(symbol)
        fi = t.fast_info
        price       = _safe_float(getattr(fi, "last_price", None))
        prev_close  = _safe_float(getattr(fi, "previous_close", None))
        change      = price - prev_close
        pct_change  = (change / prev_close * 100) if prev_close else 0.0
        volume      = int(_safe_float(getattr(fi, "three_month_average_volume", 0)))
        return {
            "price":      price,
            "change":     change,
            "pct_change": pct_change,
            "volume":     volume,
        }
    except Exception as exc:
        log.warning("Failed to fetch %s: %s", symbol, exc)
        return None


class MarketDataAgent:
    """
    Agent 2 — Market Data
    Responsibilities: fetch live prices, cache results, return MarketSnapshot.
    """

    def __init__(self):
        self._cache: Optional[MarketSnapshot] = None
        self._cache_ts: float = 0.0

    # ── Tool: fetch_market_snapshot ────────────────────────────────────────
    def fetch(self, force: bool = False) -> MarketSnapshot:
        """
        Main tool exposed to the Orchestrator.
        Returns a cached snapshot if fresh enough, otherwise fetches live data.
        """
        now = time.time()
        if not force and self._cache and (now - self._cache_ts) < REFRESH_INTERVAL:
            return self._cache

        snapshot = self._build_snapshot()
        self._cache = snapshot
        self._cache_ts = now
        return snapshot

    # ── Internal ───────────────────────────────────────────────────────────
    def _build_snapshot(self) -> MarketSnapshot:
        ts = datetime.now(timezone.utc)
        indices    = self._fetch_indices()
        watchlist  = self._fetch_watchlist()
        fx_rates   = self._fetch_fx()
        commodities = self._fetch_commodities()
        crypto     = self._fetch_crypto()

        return MarketSnapshot(
            timestamp=ts,
            indices=indices,
            watchlist=watchlist,
            fx_rates=fx_rates,
            commodities=commodities,
            crypto=crypto,
        )

    def _fetch_indices(self) -> list[IndexQuote]:
        result = []
        for name, ticker in INDICES.items():
            d = _fetch_ticker(ticker)
            if d:
                result.append(IndexQuote(
                    name=name,
                    ticker=ticker,
                    value=d["price"],
                    change=d["change"],
                    pct_change=d["pct_change"],
                ))
        return result

    def _fetch_watchlist(self) -> list[Quote]:
        result = []
        for symbol in WATCHLIST:
            d = _fetch_ticker(symbol)
            if d:
                result.append(Quote(
                    symbol=symbol,
                    price=d["price"],
                    change=d["change"],
                    pct_change=d["pct_change"],
                    volume=d["volume"],
                ))
        return result

    def _fetch_fx(self) -> list[FXRate]:
        result = []
        for pair, ticker in FX_PAIRS.items():
            d = _fetch_ticker(ticker)
            if d:
                result.append(FXRate(
                    pair=pair,
                    rate=d["price"],
                    change=d["change"],
                    pct_change=d["pct_change"],
                ))
        return result

    def _fetch_commodities(self) -> list[CommodityQuote]:
        units = {"Gold": "USD/oz", "Silver": "USD/oz", "Oil": "USD/bbl"}
        result = []
        for name, ticker in COMMODITIES.items():
            d = _fetch_ticker(ticker)
            if d:
                result.append(CommodityQuote(
                    name=name,
                    price=d["price"],
                    change=d["change"],
                    pct_change=d["pct_change"],
                    unit=units.get(name, "USD"),
                ))
        return result

    def _fetch_crypto(self) -> list[CryptoQuote]:
        result = []
        for symbol, ticker in CRYPTO.items():
            d = _fetch_ticker(ticker)
            if d:
                result.append(CryptoQuote(
                    symbol=symbol,
                    price=d["price"],
                    change=d["change"],
                    pct_change=d["pct_change"],
                ))
        return result
