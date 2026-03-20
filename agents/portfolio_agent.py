"""
Agent 4 — Portfolio Agent
Matches config.PORTFOLIO positions against live market prices,
calculates P&L, returns Portfolio object.
"""
import logging
from models import Portfolio, Position, MarketSnapshot
from config import PORTFOLIO

log = logging.getLogger(__name__)


class PortfolioAgent:
    """
    Agent 4 — Portfolio
    Responsibilities: build Position objects from config + live prices,
    aggregate into Portfolio with totals.
    """

    # ── Tool: calculate_portfolio ──────────────────────────────────────────
    def calculate(self, snapshot: MarketSnapshot) -> Portfolio:
        """
        Main tool exposed to the Orchestrator.
        Joins PORTFOLIO config with live market prices from the snapshot.
        """
        # Build a price lookup from the snapshot watchlist
        price_map: dict[str, float] = {
            q.symbol: q.price for q in snapshot.watchlist
        }

        positions: list[Position] = []
        for symbol, details in PORTFOLIO.items():
            shares    = float(details.get("shares", 0))
            avg_cost  = float(details.get("avg_cost", 0))
            cur_price = price_map.get(symbol, 0.0)

            if cur_price == 0.0:
                log.warning("No live price for %s — P&L will show $0", symbol)

            positions.append(Position(
                symbol=symbol,
                shares=shares,
                avg_cost=avg_cost,
                current_price=cur_price,
            ))

        return Portfolio(positions=positions)
