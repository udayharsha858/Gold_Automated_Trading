"""Compare fixed variants by period and by cost. python -m goldbot.report

The last period is a holdout: do not tune settings on it.
"""
from dataclasses import replace

import pandas as pd

from .backtest import run, summary
from .config import CostConfig, RiskConfig, StrategyConfig
from .data import load

BASE = StrategyConfig()
VARIANTS = {
    "combined (trend + breakout)": BASE,
    "breakout only": replace(BASE, use_trend_filter=False),
    "combined, no breakeven": replace(BASE, breakeven_r=0),
    "combined, no target": replace(BASE, target_r=50.0),
}


def main(holdout: str = "2026-01-01") -> None:
    bars = load()
    first = (bars.index[0] + pd.Timedelta(days=100)).strftime("%Y-%m-%d")
    cut = pd.Timestamp(holdout, tz="UTC")
    risk = RiskConfig()
    rows = []
    for name, cfg in VARIANTS.items():
        for cost_name, costs in {"normal": CostConfig(), "double": CostConfig(0.60, 0.20)}.items():
            for period, data, start in [("before " + holdout, bars[bars.index < cut], first),
                                        ("holdout", bars, holdout)]:
                trades, _ = run(data, cfg, risk, costs, trade_from=start, halt=False)
                rows.append({"variant": name, "costs": cost_name, "period": period,
                             **summary(trades, risk.starting_equity)})
    print(pd.DataFrame(rows).to_string(index=False))


if __name__ == "__main__":
    main()
