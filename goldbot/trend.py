"""Multi-day trend following. python -m goldbot.trend

Each day, using completed days only:
- entry: resting stop order at the N-day high (up trend) or low (down trend)
- initial stop: atr_mult x ATR from the entry
- exit: the stop trails the best daily close by atr_mult x ATR and never moves back
"""
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, replace

import numpy as np
import pandas as pd

from .backtest import run, summary
from .config import CostConfig, RiskConfig, StrategyConfig
from .data import load
from .risk import RiskManager
from .strategy import trend_series


@dataclass(frozen=True)
class TrendConfig:
    channel: int = 20
    atr_days: int = 20
    atr_mult: float = 3.0
    allow_short: bool = True
    long_swap: float = 0.06    # yearly financing as a share of position value, a guess
    short_swap: float = 0.01


def daily_bars(bars: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    """Days end at 17:00 New York, so Sunday evening belongs to Monday."""
    return signal_bars(bars, "1D")


def signal_bars(bars: pd.DataFrame, timeframe: str) -> tuple[pd.DataFrame, pd.Series]:
    """Bars the rules are calculated on, stamped in New York time plus 7 hours so days start at midnight."""
    server = bars.index.tz_convert("America/New_York").tz_localize(None) + pd.Timedelta(hours=7)
    start = pd.Series(server.floor(timeframe), index=bars.index)
    d = bars.groupby(start.values).agg({"open": "first", "high": "max", "low": "min", "close": "last"})
    return d, start


def run_trend(bars, cfg=TrendConfig(), risk=RiskConfig(), costs=CostConfig(), trade_from=None, halt=False,
              timeframe="1D"):
    """Returns trades, marked-to-market equity per signal bar, and the risk manager.

    The comments say "day" because 1D is the default; with another timeframe read "bar".
    """
    d, day = signal_bars(bars, timeframe)
    prev = d.close.shift()
    tr = pd.concat([d.high - d.low, (d.high - prev).abs(), (d.low - prev).abs()], axis=1).max(axis=1)
    atr = tr.rolling(cfg.atr_days).mean().to_numpy()
    hi = d.high.rolling(cfg.channel).max().to_numpy()
    lo = d.low.rolling(cfg.channel).min().to_numpy()
    closes = d.close.to_numpy()
    trends = trend_series(d.close, StrategyConfig())
    first = np.searchsorted(day.to_numpy(), d.index.to_numpy())    # where each signal bar starts in the 5-minute data
    first = np.append(first, len(bars))
    times = bars.index
    opens, highs, lows = (bars[c].to_numpy() for c in ("open", "high", "low"))
    dates = d.index.normalize()
    rm = RiskManager(risk)
    trades, equity, pos = [], {}, None
    start = pd.Timestamp(trade_from) if trade_from else d.index[0]
    fees = costs.spread + 2 * costs.slippage
    marked, cap, day_closed = rm.equity, np.inf, False    # marked: equity with open profit at the last bar's close
    rm.capped_days = 0
    for i in range(max(1, d.index.searchsorted(start)), len(d)):
        if dates[i] != dates[i - 1]:
            rm.new_day()
            day_closed = False
            cap = marked * (1 + risk.daily_profit_cap) if risk.daily_profit_cap else np.inf
        if not halt:
            rm.halted = False
        level, side, a = None, 0, atr[i - 1]
        if pos is None and not day_closed and not np.isnan(a):
            side = trends[i - 1]
            if side == 1 or (side == -1 and cfg.allow_short):
                level = hi[i - 1] if side == 1 else lo[i - 1]
        if pos is not None:   # one night's financing for each calendar day held
            nights = (dates[i] - dates[i - 1]).days
            rate = cfg.long_swap if pos["side"] == 1 else cfg.short_swap
            pos["swap"] += nights * rate / 365 * closes[i - 1]
        for j in range(first[i], first[i + 1]):
            o, h, l = opens[j], highs[j], lows[j]
            filled_now = False
            if pos is None:
                if level is None or not (h >= level if side == 1 else l <= level):
                    continue
                ounces = rm.size(level, level - side * cfg.atr_mult * a, costs.spread + 2 * costs.slippage)
                if ounces <= 0:
                    break
                entry = max(o, level) if side == 1 else min(o, level)
                pos = {"side": side, "entry": entry, "stop": level - side * cfg.atr_mult * a, "swap": 0.0,
                       "risk": cfg.atr_mult * a, "ounces": ounces, "entry_time": times[j], "best": entry}
                filled_now = True
            s = pos["side"]
            if ((l if s == 1 else h) - pos["stop"]) * s <= 0:
                exit_ = o if not filled_now and (o - pos["stop"]) * s < 0 else pos["stop"]
                per_oz = (exit_ - pos["entry"]) * s - costs.spread - 2 * costs.slippage - pos["swap"]
                rm.record(per_oz * pos["ounces"])
                trades.append({"side": s, "entry_time": pos["entry_time"], "exit_time": times[j], "entry": pos["entry"],
                               "exit": exit_, "pnl": per_oz * pos["ounces"], "r": per_oz / pos["risk"], "risk": pos["risk"]})
                pos = None
                if rm.equity >= cap:
                    day_closed = True
                    rm.capped_days += 1
                break   # at most one exit a day, no re-entry until tomorrow
            if cap < np.inf and not filled_now:    # the price at which the whole account is up by the daily cap
                at = pos["entry"] + s * ((cap - rm.equity) / pos["ounces"] + fees + pos["swap"])
                if ((h if s == 1 else l) - at) * s >= 0:
                    exit_ = max(o, at) if s == 1 else min(o, at)
                    per_oz = (exit_ - pos["entry"]) * s - fees - pos["swap"]
                    rm.record(per_oz * pos["ounces"])
                    trades.append({"side": s, "entry_time": pos["entry_time"], "exit_time": times[j], "entry": pos["entry"],
                                   "exit": exit_, "pnl": per_oz * pos["ounces"], "r": per_oz / pos["risk"], "risk": pos["risk"]})
                    pos, day_closed = None, True
                    rm.capped_days += 1
                    break
        close = closes[i]
        open_pnl = 0.0
        if pos is not None:
            s = pos["side"]
            open_pnl = ((close - pos["entry"]) * s - pos["swap"] - costs.spread - 2 * costs.slippage) * pos["ounces"]
            pos["best"] = max(pos["best"], close) if s == 1 else min(pos["best"], close)
            trail = pos["best"] - s * cfg.atr_mult * atr[i]
            pos["stop"] = max(pos["stop"], trail) if s == 1 else min(pos["stop"], trail)
        marked = rm.equity + open_pnl
        equity[d.index[i]] = marked
    cols = ["side", "entry_time", "exit_time", "entry", "exit", "pnl", "r", "risk"]
    return pd.DataFrame(trades, columns=cols), pd.Series(equity, dtype=float), rm


def curve_stats(equity: pd.Series, start: float) -> dict:
    full = pd.concat([pd.Series([start]), equity])
    ret = full.pct_change().dropna()
    return {"return_pct": round((full.iloc[-1] / start - 1) * 100, 1),
            "max_dd_pct": round((1 - full / full.cummax()).max() * 100, 1),
            "sharpe": round(ret.mean() / ret.std() * 252 ** 0.5, 2) if ret.std() else None}


VARIANTS = {
    "trend (20 day, 3 ATR)": TrendConfig(),
    "trend, long only": TrendConfig(allow_short=False),
    "trend, 55 day": TrendConfig(channel=55),
    "trend, 2 ATR": TrendConfig(atr_mult=2.0),
    "trend, 5 ATR": TrendConfig(atr_mult=5.0),
}


PERIODS = {"2009-2020": ("2009-08-01", "2021-01-01"),   # never looked at while writing the rules
           "2021-2025": ("2021-01-04", "2026-01-01"),
           "2026": ("2026-01-01", "2027-01-01")}
KEYS = ("trades", "win_rate", "profit_factor", "avg_r", "t_stat")


def compare(job: tuple[str, str]) -> list[dict]:
    period, label = job
    a, b = PERIODS[period]
    risk = RiskConfig()
    bars = load()
    warmup = pd.Timestamp(a, tz="UTC") - pd.Timedelta(days=200)
    bars = bars[(bars.index >= warmup) & (bars.index < pd.Timestamp(b, tz="UTC"))]
    factor = 1 if label == "normal" else 2
    costs = CostConfig(0.30 * factor, 0.10 * factor)
    d, _ = daily_bars(bars)
    days = d.index[(d.index >= a) & (d.index < b)]
    rows = []

    def add(name, trades, equity):
        s = summary(trades, risk.starting_equity)
        rows.append({"period": period, "costs": label, "variant": name, **{k: s.get(k) for k in KEYS},
                     **curve_stats(equity, risk.starting_equity)})

    for name, cfg in VARIANTS.items():
        cfg = replace(cfg, long_swap=cfg.long_swap * factor, short_swap=cfg.short_swap * factor)
        trades, equity, _ = run_trend(bars, cfg, risk, costs, trade_from=a)
        add(name, trades, equity)
    trades, _ = run(bars, StrategyConfig(), risk, costs, trade_from=a, halt=False)
    pnl = trades.groupby(pd.to_datetime(trades.day)).pnl.sum().reindex(days, fill_value=0)
    add("breakout draft", trades, risk.starting_equity + pnl.cumsum())
    if label == "normal":
        c = d.close[days]
        rows.append({"period": period, "costs": "none", "variant": "buy and hold, unleveraged",
                     **curve_stats(c / c.iloc[0] * risk.starting_equity, risk.starting_equity)})
    return rows


def main() -> None:
    with ProcessPoolExecutor() as pool:
        rows = sum(pool.map(compare, [(p, c) for p in PERIODS for c in ("normal", "double")]), [])
    print(pd.DataFrame(rows).to_string(index=False))


if __name__ == "__main__":
    main()
