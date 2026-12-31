"""Test the rules in docs/low_stop_test_plan.md. python -m goldbot.low_stop"""
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from . import luxlayout
from .confluence import pivots, results
from .data import load
from .points import load_m1
from .spread_stop import SPANS, cheap

VERSIONS = ("now", "candle", "swing", "further", "swing 3", "swing 8", "further 3", "further 8")
LOOKBACK = 100


def swing_low(low: np.ndarray, n: int) -> np.ndarray:
    """At each candle, the latest swing low known by its close that is under its own low. NaN if none in LOOKBACK candles."""
    found, out = np.flatnonzero(pivots(low, n)), np.full(len(low), np.nan)      # known at `found`, the low itself is n earlier
    upto = np.searchsorted(found, np.arange(len(low)), side="right")
    for i in range(len(low)):
        for f in found[max(0, upto[i] - LOOKBACK):upto[i]][::-1]:
            if i - (f - n) > LOOKBACK:
                break
            if low[f - n] < low[i]:
                out[i] = low[f - n]
                break
    return out


def stops(d: pd.DataFrame, version: str) -> np.ndarray:
    """Stop price for the signal at each candle."""
    c, l, h, s = d.close.to_numpy(), d.low.to_numpy(), d.high.to_numpy(), d.dip.to_numpy()
    now, room = c - s * d.R.to_numpy(), d.atr.to_numpy() / 4
    if version == "now":
        return now
    if version == "candle":
        return np.where(s >= 0, l - room, h + room)
    name, *n = version.split()
    n = int(n[0]) if n else 5
    level = np.where(s >= 0, swing_low(l, n) - room, -swing_low(-h, n) + room)
    level = np.where(np.isnan(level), now, level)
    return level if name == "swing" else np.where(s >= 0, np.minimum(level, now), np.maximum(level, now))


def test(version: str) -> pd.DataFrame:
    m, d = load_m1(), luxlayout.features(load(), 300)
    if version != "now":                                          # the present rule measures from the fill, so it keeps its own path
        d["stop"] = stops(d, version)
    distance = d.R if version == "now" else (d.close - d.stop) * d.dip
    x = luxlayout.simulate(m, cheap(d, "dip", distance), "dip", "move")
    x["r"], x["gross"], x["when"] = results(x, "bright")[0], (x.exit - x.entry) * x.side, pd.to_datetime(x.entry_time, unit="s")
    x["lost"] = x.why.str.startswith("stop") & (x.gross < 0)
    return x


def main() -> None:
    load_m1()
    with ProcessPoolExecutor(4) as pool:
        trades = dict(zip(VERSIONS, pool.map(test, VERSIONS)))
    rows = []
    for name, x in trades.items():
        both = trades["now"].merge(x, on="entry_time", suffixes=("", "_new"))
        for span, (a, b) in SPANS.items():
            y, z = x[(x.when >= a) & (x.when < b)], both[(both.when >= a) & (both.when < b)]
            r, hit, gap = y.r, z[z.lost], z.r_new - z.r
            rows.append({"span": span, "version": name, "trades": len(y), "win_%": round((r > 0).mean() * 100, 1), "avg_win": round(r[r > 0].mean(), 2),
                         "avg_loss": round(r[r <= 0].mean(), 2), "stop_$": round(y.R.median(), 2), "PF": round(r[r > 0].sum() / -r[r <= 0].sum(), 3),
                         "total_%": round(r.sum() * 0.25, 1), "t": round(r.mean() / r.std() * len(r) ** 0.5, 2), "both": len(z), "stopped": len(hit),
                         "avoided": int((~hit.lost_new).sum()), "then_won": int((~hit.lost_new & (hit.r_new > 0)).sum()),
                         "new_stops": int((z.lost_new & ~z.lost).sum()), "both_now_%": round(z.r.sum() * 0.25, 1), "both_new_%": round(z.r_new.sum() * 0.25, 1),
                         "gap_t": round(gap.mean() / gap.std() * len(gap) ** 0.5, 2) if gap.std() > 0 else 0.0})
    pd.set_option("display.width", 250, "display.max_columns", 40, "display.max_rows", 100)
    print(pd.DataFrame(rows).sort_values("span", kind="stable").to_string(index=False))


if __name__ == "__main__":
    main()
