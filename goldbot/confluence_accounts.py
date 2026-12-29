"""How often a BrightFunded 2-Step Bright account would have broken its loss limits. python -m goldbot.confluence_accounts

One-year accounts, one opened each month, 0.25% risk. Limits (4% a day, 8% in all) come from review sites and are not confirmed.
"""
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from .accounts import YEAR, breaches, days, path
from .confluence import COSTS, prepare, results, simulate
from .data import load
from .points import load_m1
from .scalp_v2 import CHARTS


def test(chart: str) -> list[dict]:
    bars = load()
    m, d, rows = load_m1(), prepare(bars, CHARTS[chart]), []
    server = (bars.index.tz_convert("America/New_York").tz_localize(None) + pd.Timedelta(hours=7)).normalize()
    calendar = np.unique(server[bars.index >= "2009-08-01"].as_unit("s").asi8 // 86400)
    month = pd.to_datetime(calendar, unit="D").to_period("M")
    starts = np.flatnonzero(np.r_[True, month[1:] != month[:-1]])
    starts = starts[starts + YEAR <= len(calendar)]
    since = np.searchsorted(calendar, pd.Timestamp("2024-01-01").timestamp() // 86400)
    for entry in ("day_break", "strong_break"):
        x = simulate(m, d, entry, "wide", CHARTS[chart])
        x["r"], _ = results(x, "bright")
        for k in ("entry_time", "exit_time"):
            x[k] = pd.to_datetime(x[k], unit="s", utc=True)
        x = x[x.entry_time >= "2009-08-01"].reset_index(drop=True)
        p = path(bars, x, COSTS["bright"][0] + 2 * COSTS["bright"][1])
        for risk in (0.0025, 0.005):
            low, close = days(p, x.r.to_numpy(), risk, calendar)
            broken = breaches(low, close, starts, 0.04, 0.08, False)
            begin = np.concatenate([[1.0], close[:-1]])[starts]
            year = close[starts + YEAR - 1] / begin - 1
            rows.append({"entry": entry, "chart": chart, "risk_%": risk * 100, "accounts": len(starts), "broken_%": round((broken > 0).mean() * 100),
                         "since_2024_broken": int((broken[starts >= since] > 0).sum()), "median_year_%": round(np.median(year) * 100, 1),
                         "worst_year_%": round(year.min() * 100, 1), "best_year_%": round(year.max() * 100, 1), "reached_+8%_%": round((year >= 0.08).mean() * 100)})
    return rows


if __name__ == "__main__":
    with ProcessPoolExecutor(2) as pool:
        print(pd.DataFrame(sum(pool.map(test, CHARTS), [])).to_string(index=False))
