"""Asian-range breakout in the direction of the daily trend.

plan_day is a pure function. A live bot can call the same function as the
backtest, so the two cannot drift apart. It returns resting stop orders, which
are placed before the breakout happens.
"""
from dataclasses import dataclass

import numpy as np
import pandas as pd

from .config import StrategyConfig


@dataclass(frozen=True)
class Order:
    side: int        # +1 buy, -1 sell
    entry: float
    stop: float
    target: float

    @property
    def risk(self) -> float:
        return abs(self.entry - self.stop)


def daily_trend(daily_close: pd.Series, cfg: StrategyConfig) -> int:
    """+1 up, -1 down, 0 unclear. Pass completed days only."""
    if len(daily_close) < max(cfg.trend_ema, cfg.trend_momentum + 1):
        return 0
    last = daily_close.iloc[-1]
    ema = daily_close.ewm(span=cfg.trend_ema, adjust=False).mean().iloc[-1]
    past = daily_close.iloc[-1 - cfg.trend_momentum]
    if last > ema and last > past:
        return 1
    if last < ema and last < past:
        return -1
    return 0


def trend_series(close: pd.Series, cfg: StrategyConfig) -> np.ndarray:
    """daily_trend after every bar at once: value i uses closes up to and including i."""
    ema = close.ewm(span=cfg.trend_ema, adjust=False).mean()
    past = close.shift(cfg.trend_momentum)
    trend = np.where((close > ema) & (close > past), 1, np.where((close < ema) & (close < past), -1, 0))
    trend[: max(cfg.trend_ema, cfg.trend_momentum + 1) - 1] = 0
    return trend


def plan_day(range_high: float, range_low: float, trend: int, cfg: StrategyConfig) -> list[Order]:
    mid = (range_high + range_low) / 2
    width_pct = (range_high - range_low) / mid * 100
    if not cfg.min_range_pct <= width_pct <= cfg.max_range_pct:
        return []
    sides = [1, -1]
    if cfg.use_trend_filter:
        sides = [trend] if trend else []
    buffer = mid * cfg.buffer_pct / 100
    orders = []
    for side in sides:
        edge, opposite = (range_high, range_low) if side == 1 else (range_low, range_high)
        entry = edge + side * buffer
        distance = min(abs(entry - opposite), entry * cfg.max_stop_pct / 100)
        orders.append(Order(side, entry, entry - side * distance, entry + side * cfg.target_r * distance))
    return orders
