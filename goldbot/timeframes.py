"""The trend rules on different bar sizes. python -m goldbot.timeframes"""
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace

import pandas as pd

from .backtest import summary
from .config import CostConfig, RiskConfig
from .data import load
from .trend import PERIODS, TrendConfig, curve_stats, run_trend

TIMEFRAMES = ("5min", "15min", "30min", "1h", "4h", "1D")


def test(job: tuple[str, str, int]) -> dict:
    timeframe, period, factor = job
    a, b = PERIODS[period]
    bars = load()
    bars = bars[(bars.index >= pd.Timestamp(a, tz="UTC") - pd.Timedelta(days=200)) & (bars.index < pd.Timestamp(b, tz="UTC"))]
    cfg = TrendConfig()
    cfg = replace(cfg, long_swap=cfg.long_swap * factor, short_swap=cfg.short_swap * factor)
    risk = RiskConfig()
    trades, equity, _ = run_trend(bars, cfg, risk, CostConfig(0.30 * factor, 0.10 * factor), trade_from=a, timeframe=timeframe)
    s = summary(trades, risk.starting_equity)
    years = (pd.Timestamp(min(b, "2026-11-14")) - pd.Timestamp(a)).days / 365.25
    return {"timeframe": timeframe, "costs": {0: "none", 1: "normal", 2: "double"}[factor], "period": period,
            "trades_per_year": round(s["trades"] / years), **{k: s.get(k) for k in ("trades", "win_rate", "profit_factor", "avg_r", "t_stat")},
            **curve_stats(equity.groupby(equity.index.normalize()).last(), risk.starting_equity)}


def main() -> None:
    jobs = [(t, p, f) for t in TIMEFRAMES for f in (1, 0, 2) for p in PERIODS]
    with ProcessPoolExecutor() as pool:
        print(pd.DataFrame(pool.map(test, jobs)).to_string(index=False))


if __name__ == "__main__":
    main()
