"""Where the ADX and DI filter of the SL1 rule helps and where it costs money. python -m goldbot.filter_analysis"""
import numpy as np
import pandas as pd

from .confluence import results
from .data import load
from .levels_filter import lines, simulate
from .luxlayout import features
from .points import load_m1
from .scalp_v2 import PERIODS

EARLY, RISK = pd.Timestamp("2019-01-01"), 0.25
LEVELS = (0, 15, 18, 20, 22, 25, 28, 30, 35, 40, 45, 50, 999)


def pf(r: pd.Series) -> float:
    return round(r[r > 0].sum() / -r[r <= 0].sum(), 2) if (r <= 0).any() else np.nan


def add_state(x: pd.DataFrame, m: dict, d: pd.DataFrame) -> pd.DataFrame:
    """Each trade with its result after BrightFunded costs and ADX and DI of the last candle finished before SL1 was touched."""
    at = m["t"][np.searchsorted(m["utc"], x.entry_time)]
    k = np.searchsorted(d.end.to_numpy(), at, side="right") - 1
    adx, gap = d.adx.to_numpy(), ((d.plus - d.minus).to_numpy()[k] * x.side.to_numpy())
    return x.assign(r=results(x, "bright")[0], when=pd.to_datetime(x.entry_time, unit="s"), adx=adx[k], gap=gap, rising=adx[k] > adx[k - 3])


def split(x: pd.DataFrame, by) -> pd.DataFrame:
    a, b = x.when < EARLY, x.when >= EARLY
    rows = {}
    for name, g in x.groupby(by, observed=True):
        rows[name] = {"trades": len(g), "wins": int((g.r > 0).sum()), "win_%": round((g.r > 0).mean() * 100, 1), "PF": pf(g.r), "total_%": round(g.r.sum() * RISK, 1),
                      "avg_R": round(g.r.mean(), 3), "t": round(g.r.mean() / g.r.std() * len(g) ** 0.5, 1),
                      "PF_2009-18": pf(g.r[a]), "tot_2009-18": round(g.r[a].sum() * RISK, 1), "PF_2019-26": pf(g.r[b]), "tot_2019-26": round(g.r[b].sum() * RISK, 1),
                      "PF_2024-26": pf(g.r[g.when >= "2024"])}
    return pd.DataFrame(rows).T


def main() -> None:
    m, d = load_m1(), lines(features(load(), 900))
    a, b = PERIODS["all"]
    inside = lambda y: y[(pd.to_datetime(y.entry_time, unit="s") >= a) & (pd.to_datetime(y.entry_time, unit="s") < b)].reset_index(drop=True)
    x = add_state(inside(simulate(m, d, "plain", "tp2")), m, d)
    pd.set_option("display.width", 250, "display.max_columns", 40, "display.max_rows", 200)
    x["ADX"] = pd.cut(x.adx, [0, 15, 18, 22, 25, 30, 35, 40, 50, 101], right=False)
    x["DI"] = np.where(x.gap > 0, "with", "against")
    x["DI gap"] = pd.cut(x.gap, [-101, -30, -20, -15, -10, -5, 0, 101])
    x["ADX3"] = np.where(x.rising, "rising", "falling")
    print(split(x, lambda i: "all"), "\n")
    for by in ("ADX", "DI", "DI gap", "ADX3", ["DI", "ADX"], ["DI", "ADX3"]):
        print(split(x, by).to_string(), "\n")
    s = x[(x.adx >= 22) & (x.gap < 0)]
    print("SKIPPED BY THE FILTER\n", split(s, lambda i: "all").to_string(), "\n")
    for by in ("ADX", "DI gap", "ADX3", ["ADX3", "ADX"]):
        print(split(s, by).to_string(), "\n")
    print("skipped winners bring %", round(s.r[s.r > 0].sum() * RISK, 1), "skipped losers cost %", round(-s.r[s.r <= 0].sum() * RISK, 1), "\n")
    weeks = np.unique(d.day[(d.index >= a) & (d.index < b)])
    weeks = (pd.to_datetime(weeks, unit="D").dayofweek < 5).sum() / 5
    rising = (d.adx > d.adx.shift(3)).to_numpy()
    out = []
    for level in (*LEVELS, "22 and rising", "25 and rising"):
        number = float(str(level).split()[0])
        strong = (d.adx >= number) & (rising | (number == level))
        side = np.where(strong, np.sign(d.plus - d.minus), 0).astype(int)
        y = inside(simulate(m, d.assign(support=side), "di", "tp2"))
        r, when = pd.Series(results(y, "bright")[0]), pd.to_datetime(y.entry_time, unit="s")
        out.append({"level": level, "trades": len(y), "a_week": round(len(y) / weeks, 1), "win_%": round((r > 0).mean() * 100, 1), "PF": pf(r), "total_%": round(r.sum() * RISK, 1),
                    **{f"{k} {n}": f(r[q]) for n, q in (("2009-18", when < EARLY), ("2019-26", when >= EARLY), ("2024-26", when >= "2024"), ("2026", when >= "2026"))
                       for k, f in (("PF", pf), ("tot", lambda v: round(v.sum() * RISK, 1)))}})
    print(pd.DataFrame(out).to_string(index=False))


if __name__ == "__main__":
    main()
