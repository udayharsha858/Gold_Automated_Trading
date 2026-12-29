"""Test the rules in docs/spread_stop_test_plan.md. python -m goldbot.spread_stop"""
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from . import levels_filter, luxlayout
from .confluence import results
from .data import load
from .points import load_m1
from .scalp_v2 import PERIODS

VERSIONS = {"now": (0, 0), "no allowance": (0, -0.2), "+ spread": (0.2, 0.2), "+ all costs": (0.48, 0.48), "skip": (0, 0)}
SPANS = {"2009-2018": PERIODS["2009-2018"], "2019-2026": PERIODS["2019-2026"], "2022-2026": ("2022-01-01", PERIODS["all"][1]), "2009-2026": PERIODS["all"]}


def cheap(d: pd.DataFrame, signal: str, distance: pd.Series, cost: float = 0.48, share: float = 0.08) -> pd.DataFrame:
    """Leave out the signals whose costs are over this share of the stop distance."""
    return d.assign(**{signal: np.where(distance >= cost / share, d[signal], 0)})


def test(rule: str) -> list:
    m, trend = load_m1(), rule == "Trend"
    d = luxlayout.features(load(), 300 if trend else 900)
    d = d if trend else levels_filter.lines(d, level=25)
    signal, distance = ("dip", d.R) if trend else ("lux", d.R * (levels_filter.STOP - 1))
    rows, trades = [], {}
    for name, wider in VERSIONS.items():
        e = cheap(d, signal, distance) if name == "skip" else d
        x = luxlayout.simulate(m, e, "dip", "move", wider) if trend else levels_filter.simulate(m, e, "di", "tp2", wider)
        x["r"], x["gross"], x["when"] = results(x, "bright")[0], (x.exit - x.entry) * x.side, pd.to_datetime(x.entry_time, unit="s")
        x["lost"] = x.why.str.startswith("stop") & (x.gross < 0)
        trades[name] = x
    for name, x in trades.items():
        both = trades["now"].merge(x, on="entry_time", suffixes=("", "_new"))
        for span, (a, b) in SPANS.items():
            y, z = x[(x.when >= a) & (x.when < b)], both[(both.when >= a) & (both.when < b)]
            hit, r = z[z.lost], y.r
            rows.append({"rule": rule, "version": name, "span": span, "trades": len(y), "wins": int((r > 0).sum()), "win_%": round((r > 0).mean() * 100, 1),
                         "avg_win": round(r[r > 0].mean(), 2), "avg_loss": round(r[r <= 0].mean(), 2), "avg_loss_$": round(-(y.gross[r <= 0]).mean(), 2),
                         "PF": round(r[r > 0].sum() / -r[r <= 0].sum(), 3), "total_%": round(r.sum() * 0.25, 1), "stop hits": int(y.lost.sum()),
                         "avoided": int((~hit.lost_new).sum()), "avoided, then won": int((~hit.lost_new & (hit.r_new > 0)).sum())})
    return rows


def main() -> None:
    load_m1()
    with ProcessPoolExecutor(2) as pool:
        table = pd.DataFrame(sum(pool.map(test, ("Trend", "SL1")), []))
    pd.set_option("display.width", 250, "display.max_columns", 40, "display.max_rows", 100)
    print(table.sort_values(["rule", "span"], kind="stable").to_string(index=False))


if __name__ == "__main__":
    main()
