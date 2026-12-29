"""Risk limits. These sit between the strategy and any broker."""
from .config import RiskConfig


class RiskManager:
    def __init__(self, cfg: RiskConfig):
        self.cfg = cfg
        self.equity = cfg.starting_equity
        self.peak = self.equity
        self.day_start = self.equity
        self.halted = False

    def new_day(self) -> None:
        self.day_start = self.equity

    def can_trade(self) -> bool:
        if self.halted or self.equity <= 0:
            return False
        return self.equity > self.day_start * (1 - self.cfg.daily_loss_limit)

    def size(self, entry: float, stop: float, cost_per_oz: float = 0.0) -> float:
        """Ounces to trade so that a full stop-out, costs included, loses risk_per_trade."""
        distance = abs(entry - stop)
        if distance <= 0 or not self.can_trade():
            return 0.0
        by_risk = self.equity * self.cfg.risk_per_trade / (distance + cost_per_oz)
        return min(by_risk, self.equity * self.cfg.max_leverage / entry)

    def record(self, pnl: float) -> None:
        self.equity += pnl
        self.peak = max(self.peak, self.equity)
        if self.equity <= self.peak * (1 - self.cfg.max_drawdown):
            self.halted = True   # stays halted until a person restarts it
