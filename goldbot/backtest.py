"""Bar-by-bar backtest.

When one bar touches both stop and target the stop is assumed to come first,
because bars do not record the order. Gaps through a level fill at the open.
"""
from dataclasses import asdict, dataclass

import pandas as pd

from .config import CostConfig, RiskConfig, StrategyConfig
from .risk import RiskManager
from .strategy import Order, daily_trend, plan_day


@dataclass
class Trade:
    day: object
    side: int
    entry_time: pd.Timestamp
    exit_time: pd.Timestamp
    entry: float
    exit: float
    ounces: float
    reason: str
    pnl: float
    r: float


def simulate_day(bars: pd.DataFrame, orders: list[Order], cfg: StrategyConfig):
    """Follow one day's orders. bars run from range_end to flat_time, column `minute` included.

    Returns (order, entry_time, entry, exit_time, exit, reason) or None.
    """
    order = None
    entry = stop = 0.0
    entry_time = None
    last = None
    for ts, o, h, l, c, minute in bars[["open", "high", "low", "close", "minute"]].itertuples(name=None):
        filled_now = False
        if order is None:
            if minute >= cfg.entry_end:
                return None
            hit = [x for x in orders if (h >= x.entry if x.side == 1 else l <= x.entry)]
            if not hit:
                continue
            order = min(hit, key=lambda x: abs(o - x.entry))   # nearest to the open fills first
            entry = max(o, order.entry) if order.side == 1 else min(o, order.entry)
            entry_time, stop, filled_now = ts, order.stop, True
        s = order.side
        against, favour = (l, h) if s == 1 else (h, l)
        if (against - stop) * s <= 0:
            gapped = not filled_now and (o - stop) * s < 0
            reason = "breakeven" if stop == entry else "stop"
            return order, entry_time, entry, ts, o if gapped else stop, reason
        # On the fill bar the favourable extreme may predate the fill, so it is not credited.
        if not filled_now:
            if (favour - order.target) * s >= 0:
                return order, entry_time, entry, ts, order.target, "target"
            if cfg.breakeven_r and (favour - (entry + s * cfg.breakeven_r * order.risk)) * s >= 0:
                stop = entry   # takes effect from the next bar
        last = (ts, c)
    if order is None or last is None:
        return None
    return order, entry_time, entry, last[0], last[1], "session end"


def run(bars: pd.DataFrame, cfg=StrategyConfig(), risk=RiskConfig(), costs=CostConfig(),
        trade_from=None, halt=True) -> tuple[pd.DataFrame, RiskManager]:
    """bars: UTC-indexed open/high/low/close. trade_from: earlier days only warm up the trend."""
    df = bars.copy()
    local = df.index.tz_convert(cfg.timezone)
    df["day"] = local.date
    df["minute"] = local.hour * 60 + local.minute
    closes = df.groupby("day")["close"].last()
    # Sunday evening opens are a few bars, not a trading day.
    closes = closes[[d.weekday() < 5 for d in closes.index]]
    rm = RiskManager(risk)
    trades = []
    start = pd.Timestamp(trade_from).date() if trade_from else None
    for day, d in df.groupby("day"):
        if day.weekday() >= 5 or (start and day < start):
            continue
        rng = d[(d.minute >= cfg.range_start) & (d.minute < cfg.range_end)]
        session = d[(d.minute >= cfg.range_end) & (d.minute < cfg.flat_time)]
        if rng.empty or session.empty:
            continue
        rm.new_day()
        if not halt:
            rm.halted = False
        trend = daily_trend(closes[closes.index < day], cfg)
        orders = plan_day(rng.high.max(), rng.low.min(), trend, cfg)
        if not orders or not rm.can_trade():
            continue
        result = simulate_day(session, orders, cfg)
        if result is None:
            continue
        order, t0, entry, t1, exit_, reason = result
        cost = costs.spread + costs.slippage * (1 if reason == "target" else 2)
        ounces = rm.size(order.entry, order.stop, costs.spread + 2 * costs.slippage)
        per_oz = (exit_ - entry) * order.side - cost
        pnl = per_oz * ounces
        rm.record(pnl)
        trades.append(asdict(Trade(day, order.side, t0, t1, entry, exit_, ounces, reason, pnl,
                                   per_oz / order.risk)))
    return pd.DataFrame(trades, columns=list(Trade.__dataclass_fields__)), rm


def summary(trades: pd.DataFrame, start: float) -> dict:
    if trades.empty:
        return {"trades": 0}
    equity = start + trades.pnl.cumsum()
    peak = equity.cummax().clip(lower=start)
    losses = -trades.pnl[trades.pnl < 0].sum()
    n = len(trades)
    return {
        "trades": n,
        "win_rate": round((trades.pnl > 0).mean() * 100, 1),
        "profit_factor": round(trades.pnl[trades.pnl > 0].sum() / losses, 2) if losses else None,
        "avg_r": round(trades.r.mean(), 3),
        "t_stat": round(trades.r.mean() / (trades.r.std() / n ** 0.5), 2) if n > 2 else None,
        "return_pct": round((equity.iloc[-1] / start - 1) * 100, 1),
        "max_drawdown_pct": round(((peak - equity) / peak).max() * 100, 1),
    }
