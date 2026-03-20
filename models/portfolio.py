"""Portfolio and position models."""
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Position:
    """A single portfolio holding."""
    symbol: str
    shares: float
    avg_cost: float          # average purchase price per share
    current_price: float = 0.0

    @property
    def cost_basis(self) -> float:
        return self.shares * self.avg_cost

    @property
    def market_value(self) -> float:
        return self.shares * self.current_price

    @property
    def pnl(self) -> float:
        return self.market_value - self.cost_basis

    @property
    def pct_return(self) -> float:
        if self.cost_basis == 0:
            return 0.0
        return (self.pnl / self.cost_basis) * 100

    @property
    def sentiment(self) -> str:
        r = self.pct_return
        if r >= 20:   return "🚀"
        if r >= 10:   return "😊"
        if r >= 0:    return "😐"
        if r >= -10:  return "😟"
        return "😱"


@dataclass
class Portfolio:
    """Aggregated portfolio across all positions."""
    positions: list[Position] = field(default_factory=list)

    @property
    def total_value(self) -> float:
        return sum(p.market_value for p in self.positions)

    @property
    def total_cost(self) -> float:
        return sum(p.cost_basis for p in self.positions)

    @property
    def total_pnl(self) -> float:
        return self.total_value - self.total_cost

    @property
    def total_pct_return(self) -> float:
        if self.total_cost == 0:
            return 0.0
        return (self.total_pnl / self.total_cost) * 100

    @property
    def overall_sentiment(self) -> str:
        r = self.total_pct_return
        if r >= 20:   return "🚀 Excellent"
        if r >= 10:   return "😊 Good"
        if r >= 0:    return "😐 Flat"
        if r >= -10:  return "😟 Concerning"
        return "😱 Critical"
