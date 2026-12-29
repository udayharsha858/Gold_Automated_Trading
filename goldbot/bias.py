"""Test the rules in docs/bias_test_plan.md. python -m goldbot.bias [results.csv]"""
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from .confluence import COSTS, pivots, results
from .data import load
from .luxlayout import RISKS, account, features, rate, simulate
from .points import load_m1
from .scalp_v2 import CHARTS, PERIODS

ENTRIES, EXITS = ("any", "two", "three", "sequence"), ("move", "target", "tracer")


def line_break(h: np.ndarray, c: np.ndarray, n: int = 5) -> np.ndarray:
    """Buy side: first close above the line through the last two swing highs, when the second is lower."""
    found, out, old, line = pivots(-h, n), np.zeros(len(c), bool), None, None
    for i in range(len(c)):
        if found[i]:
            k = i - n
            line = (k, h[k], (h[k] - h[old]) / (k - old)) if old is not None and h[k] < h[old] else None
            old = k
        if line and c[i] > line[1] + line[2] * (i - line[0]):
            out[i], line = True, None
    return out


def signs(bars: pd.DataFrame, seconds: int) -> pd.DataFrame:
    d = features(bars, seconds)
    h, l, c, way = (d[k].to_numpy() for k in ("high", "low", "close", "way"))
    d["line"] = line_break(h, c).astype(int) - line_break(-l, -c).astype(int)
    for k in ENTRIES:
        d[k] = 0
    for s in (1, -1):
        now = pd.DataFrame({k: d[k] == s for k in ("eq_sweep", "choch", "line")})
        seen = lambda n: now.rolling(n, min_periods=1).max().sum(axis=1)
        fresh, ok = now.any(axis=1), way == s
        turned = now.choch | now.line
        swept = now.eq_sweep.shift(fill_value=False).rolling(24, min_periods=1).max() > 0
        for k, rule in (("any", fresh), ("two", fresh & (seen(12) >= 2)), ("three", fresh & (seen(24) == 3)), ("sequence", turned & swept)):
            d.loc[rule & ok, k] = s
    d.loc[d.index[:400], list(ENTRIES)] = 0
    return d


def test(chart: str) -> tuple[list, list]:
    m, d, rows, risk = load_m1(), signs(load(), CHARTS[chart]), [], []
    for entry in ENTRIES + ("random",):
        for exit_ in EXITS:
            x = simulate(m, d, entry, exit_)
            when = pd.to_datetime(x.entry_time, unit="s")
            for period, (a, b) in PERIODS.items():
                part = x[(when >= a) & (when < b)]
                calendar = np.unique(d.day[(d.index >= a) & (d.index < b)])
                calendar = calendar[pd.to_datetime(calendar, unit="D").dayofweek < 5]
                rows += [{"entry": entry, "exit": exit_, "chart": chart, "period": period, "cost": cost, **rate(part, cost, len(calendar))} for cost in COSTS]
                if period in ("all", "2024-2026"):
                    r, _ = results(part, "bright")
                    risk += [{"entry": entry, "exit": exit_, "chart": chart, "period": period, **account(part, r, v, calendar)} for v in RISKS]
    return rows, risk


def main() -> None:
    load_m1()
    with ProcessPoolExecutor(2) as pool:
        table, risk = (pd.DataFrame(sum(x, [])) for x in zip(*pool.map(test, CHARTS)))
    if len(sys.argv) > 1:
        table.to_csv(sys.argv[1], index=False)
        risk.to_csv(sys.argv[1].replace(".csv", "_risk.csv"), index=False)
    key = ["entry", "exit", "chart"]
    pf, t = (table.pivot(index=key, columns=["period", "cost"], values=v) for v in ("pf", "t"))
    ok = pd.Series(True, index=pf.index)
    for period, need in (("2009-2018", 3.4), ("2019-2026", 1.7)):
        ok &= (pf[(period, "bright")] >= 1.10) & (pf[(period, "double")] > 1) & (t[(period, "bright")] >= need)
    pd.set_option("display.width", 250, "display.max_columns", 50, "display.max_rows", 500)
    print("passed:", list(ok[ok].index))
    show = table[table.cost == "bright"]
    print(show.pivot(index=key, columns="period", values=["a_day", "win", "pf", "avg_r"]).to_string())
    print("no costs\n", table[table.cost == "free"].pivot(index=key, columns="period", values=["pf", "t"]).to_string())
    print(risk[(risk.entry != "random") & (risk.exit == "move")].to_string(index=False))


if __name__ == "__main__":
    main()
