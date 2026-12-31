"""Months and runs of wins and losses with both demo bots, one trade at a time. python -m goldbot.runs"""
import numpy as np
import pandas as pd

from . import levels_filter as sl1, luxlayout as lux
from .confluence import results
from .data import load
from .one_trade import together
from .points import load_m1
from .spread_stop import cheap


def main() -> None:
    m, bars = load_m1(), load()
    d5, d15 = lux.features(bars, 300), sl1.lines(lux.features(bars, 900), level=25)
    x = pd.concat(together(m, cheap(d5, "dip", d5.R), cheap(d15, "lux", 1.1 * d15.R)))
    x["r"], x["when"] = results(x, "bright")[0], pd.to_datetime(x.exit_time, unit="s")
    x = x[pd.to_datetime(x.entry_time, unit="s") >= "2022"].sort_values("exit_time").reset_index(drop=True)
    for since in ("2022", "2026"):
        y = x[x.when >= since].reset_index(drop=True)
        month = y.r.groupby(y.when.dt.to_period("M")).agg(["sum", "size"])
        month = month.reindex(pd.period_range(month.index[0], month.index[-1], freq="M"), fill_value=0)
        s = month["sum"]
        print("\nsince", since, "trades", len(y), "months", len(s), "up", (s > 0).sum(), "| gross wins/losses at 0.5%:", round(y.r[y.r > 0].sum() / 2, 1), round(y.r[y.r <= 0].sum() / 2, 1))
        for risk in (0.5, 1.0):
            print(f"  risk {risk}: best {s.max() * risk:.1f} {s.idxmax()}, worst {s.min() * risk:.1f} {s.idxmin()}, months at +8%: {(s * risk >= 8).sum()}, at +4%: {(s * risk >= 4).sum()}, at -4%: {(s * risk <= -4).sum()}")
        win = y.r > 0
        run = (win != win.shift()).cumsum()
        g = y.groupby(run).agg(n=("r", "size"), total=("r", "sum"), a=("when", "min"), b=("when", "max"), win=("r", lambda v: v.iloc[0] > 0))
        for w in (True, False):
            k = g[g.win == w].sort_values(["n", "total"], ascending=[False, not w]).iloc[0]
            print("  longest", "wins" if w else "losses", k.n, f"{k.total * .5:.1f}% at 0.5%", k.a, k.b)
        if since == "2026":
            print((month.assign(half=s / 2, one=s)).round(1).to_string())
        after = s.shift(-1).dropna()
        good, bad = after[s[after.index] > 0], after[s[after.index] <= 0]
        print("  after an up month:", len(good), "up again", (good > 0).sum(), "mean at 0.5%", round(good.mean() / 2, 2), "| after a down month:", len(bad), "up", (bad > 0).sum(), "mean", round(bad.mean() / 2, 2), "| corr", round(np.corrcoef(s[:-1], s[1:])[0, 1], 2))
        w = win.to_numpy()
        for n in (1, 2, 3, 4):
            for label, v in (("wins", w), ("losses", ~w)):
                hit = np.array([v[i - n:i].all() for i in range(n, len(w))])
                nxt = w[n:][hit]
                print(f"  after {n} {label}: {len(nxt)} times, next won {nxt.mean() * 100:.0f}%, mean {y.r[n:][hit].mean() / 2:.3f}%", end=";")
        print("\n  all: won", round(w.mean() * 100), "mean", round(y.r.mean() / 2, 3))


if __name__ == "__main__":
    main()
