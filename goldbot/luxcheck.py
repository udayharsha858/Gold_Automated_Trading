"""Follow-up to docs/luxalgo_test_results.md, done after seeing the results. python -m goldbot.luxcheck"""
from concurrent.futures import ProcessPoolExecutor
from unittest import mock

import numpy as np
import pandas as pd

from .data import load
from .luxstyle import PERIODS, score, signals, simulate
from .trend import run_trend, signal_bars


def cut(x: pd.DataFrame, period: str) -> pd.DataFrame:
    a, b = PERIODS[period]
    return x[(x.entry_time >= pd.Timestamp(a, tz="UTC")) & (x.entry_time < pd.Timestamp(b, tz="UTC"))]


def show(name: str, x: pd.DataFrame) -> list[str]:
    rows = []
    for p in PERIODS:
        y = cut(x, p)
        n, d = score(y, 1), score(y, 2)
        rows.append(f"{name:22} {p:17} n={len(y):4} pf={n['pf']:.2f} double={d['pf']:.2f} t={n['t']:.2f} return={n['return']:.1f} dd={n['max_dd']:.1f}")
    return rows


def seeds(job: tuple[str, int]) -> tuple[str, dict]:
    tf, seed = job
    bars = load()
    d, start = signal_bars(bars, tf)
    make = np.random.default_rng
    with mock.patch("numpy.random.default_rng", lambda _: make(seed)):
        x = simulate(bars, d, start, signals(d, "random"))
    return tf, {p: score(cut(x, p), 1)["pf"] for p in PERIODS}


def ours(tf: str) -> list[str]:
    """The present trend rules (goldbot/trend.py), scored the same way."""
    bars = load()
    x, _, _ = run_trend(bars, trade_from="2009-08-01", timeframe=tf)
    x["limit_fill"] = False
    x["nights"] = (x.exit_time.dt.normalize() - x.entry_time.dt.normalize()).dt.days
    x["risk"] = ((x.exit - x.entry) * x.side - 0.50 - x.nights * np.where(x.side == 1, 0.06, 0.01) / 365 * x.entry) / x.r
    return show(f"present trend {tf}", x)


def strong(tf: str) -> list[str]:
    bars = load()
    d, start = signal_bars(bars, tf)
    x = simulate(bars, d, start, signals(d, "trail_strong"))
    return show(f"trail_strong {tf}", x) + show(f"  buys only {tf}", x[x.side == 1]) + show(f"  sells only {tf}", x[x.side == -1])


def main() -> None:
    with ProcessPoolExecutor(4) as pool:
        a = [pool.submit(f, tf) for tf in ("1h", "4h") for f in (strong, ours)]
        b = pool.map(seeds, [(tf, s) for tf in ("1h", "4h") for s in range(2, 22)])
        for x in a:
            print("\n".join(x.result()))
        r = pd.DataFrame([{"tf": tf, **v} for tf, v in b])
    print(r.groupby("tf").quantile([0.05, 0.5, 0.95]).round(2).to_string())


if __name__ == "__main__":
    main()
