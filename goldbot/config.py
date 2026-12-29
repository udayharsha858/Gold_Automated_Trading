"""Every number the strategy uses. All are starting guesses until a backtest supports them."""
from dataclasses import dataclass


@dataclass(frozen=True)
class StrategyConfig:
    timezone: str = "Europe/London"   # session times follow London daylight saving
    range_start: int = 0              # Asian range, minutes after London midnight
    range_end: int = 7 * 60
    entry_end: int = 16 * 60          # unfilled orders are cancelled here
    flat_time: int = 20 * 60          # any open trade is closed here
    min_range_pct: float = 0.30       # skip days that are too quiet
    max_range_pct: float = 1.60       # skip days that already moved
    buffer_pct: float = 0.02          # entry sits this far beyond the range
    max_stop_pct: float = 0.60        # stop is never wider than this
    target_r: float = 2.5             # take profit, in multiples of risk
    breakeven_r: float = 1.5          # move stop to entry here; 0 turns it off
    use_trend_filter: bool = True     # only trade in the daily trend direction
    trend_ema: int = 50
    trend_momentum: int = 20


@dataclass(frozen=True)
class RiskConfig:
    starting_equity: float = 10_000.0
    risk_per_trade: float = 0.005     # 0.5% of equity
    daily_loss_limit: float = 0.02    # no new trades that day beyond this
    daily_profit_cap: float = 0.0     # 0.03 closes the day at +3%, open profit included; 0 is off
    max_drawdown: float = 0.10        # bot stops completely beyond this
    max_leverage: float = 10.0


@dataclass(frozen=True)
class CostConfig:
    """US dollars per ounce."""
    spread: float = 0.30              # paid once per round trip
    slippage: float = 0.10            # paid on each stop or market fill
