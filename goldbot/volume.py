"""Test the rules in docs/volume_test_plan.md. python -m goldbot.volume data/ticks

The folder holds the quotes per minute of each month, made from HistData's tick zips with goldbot.ticks."""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from . import levels_filter as sl1, luxlayout as lux
from .confluence import results
from .data import load
from .one_trade import together
from .points import load_m1
from .spread_stop import cheap

FILTERS = {"now": None, "skip high": lambda v, a=1.5: v > a, "only high": lambda v, a=1.5: ~(v > a), "skip low": lambda v, a=1.0: v < a}
SPANS = {"2009-2018": ("2009", "2019"), "2019-2026": ("2019", "2027"), "2022-2026": ("2022", "2027"), "2026": ("2026", "2027"), "2009-2026": ("2009", "2027")}


def load_ticks(folder: str) -> pd.Series:
    """Quotes per minute in server time (New York plus 7 hours)."""
    x = pd.concat([pd.read_csv(p, index_col=0) for p in sorted(Path(folder).glob("c_*.csv"))]).ticks
    x.index = pd.to_datetime(x.index, format="%Y%m%d %H%M") + pd.Timedelta(hours=5)                      # London clock, see goldbot.data
    x = x.groupby(level=0).sum().tz_localize("Europe/London", ambiguous="NaT", nonexistent="NaT")
    x = x[x.index.notna()].tz_convert("America/New_York").tz_localize(None)
    x.index += pd.Timedelta(hours=7)
    return x


def relative(ticks: pd.Series, index: pd.DatetimeIndex, seconds: int, days: int = 20) -> pd.DataFrame:
    """Quotes in each candle, and that number over the average at the same clock time on the days before."""
    v = ticks.groupby(ticks.index.floor(f"{seconds}s")).sum().reindex(index)
    usual = v.groupby(index.hour * 60 + index.minute).transform(lambda x: x.rolling(days, min_periods=10).mean().shift())
    return pd.DataFrame({"ticks": v, "rv": v / usual})


def finish(x: pd.DataFrame, rv: np.ndarray) -> pd.DataFrame:
    x = x.copy()
    x["r"], x["when"] = results(x, "bright")[0], pd.to_datetime(x.entry_time, unit="s")
    x["free"] = results(x, "free")[0]
    x["rv"] = rv
    return x


def signal_rv(m: dict, d: pd.DataFrame, x: pd.DataFrame, touch: bool = False) -> np.ndarray:
    if "signal" in x and not touch:
        return d.rv.to_numpy()[x.signal]
    t = m["t"][np.searchsorted(m["utc"], x.entry_time)]
    return d.rv.to_numpy()[np.searchsorted(d.end.to_numpy(), t, side="right") - 1]


def summary(x: pd.DataFrame, risk: float = 0.5) -> dict:
    r = x.sort_values("exit_time").r
    if r.empty:
        return {"trades": 0}
    total = r.cumsum() * risk
    return {"trades": len(r), "won_%": round((r > 0).mean() * 100), "PF": round(r[r > 0].sum() / -r[r <= 0].sum(), 2), "total_%": round(r.sum() * risk, 1),
            "fall_%": round((np.maximum(total.cummax(), 0) - total).max(), 1)}


def gap(out: pd.Series, kept: pd.Series) -> dict:
    """Average result of the removed trades against the kept ones, and the t of the difference."""
    if min(len(out), len(kept)) < 5:
        return {"removed": len(out), "kept": len(kept)}
    return {"removed": len(out), "avg removed": round(out.mean(), 3), "kept": len(kept), "avg kept": round(kept.mean(), 3),
            "t": round((kept.mean() - out.mean()) / (out.var() / len(out) + kept.var() / len(kept)) ** 0.5, 2)}


def prepare(folder: str, limit: bool = True) -> tuple[pd.DataFrame, pd.DataFrame]:
    bars, ticks = load(), load_ticks(folder)
    d5, d15 = lux.features(bars, 300), sl1.lines(lux.features(bars, 900), level=25)
    d5, d15 = d5.join(relative(ticks, d5.index, 300)), d15.join(relative(ticks, d15.index, 900))
    if limit:
        d5, d15 = cheap(d5, "dip", d5.R), cheap(d15, "lux", (sl1.STOP - 1) * d15.R)
    return d5, d15


def filtered(d: pd.DataFrame, signal: str, bad) -> pd.DataFrame:
    return d if bad is None else d.assign(**{signal: np.where(bad(d.rv), 0, d[signal])})


def run(job: tuple) -> tuple[str, str, pd.DataFrame]:
    kind, name, bad = job
    m, d5, d15 = load_m1(), D5, D15
    if kind == "Trend":
        d = filtered(d5, "dip", bad)
        x = lux.simulate(m, d, "dip", "move")
        x = finish(x, signal_rv(m, d, x.assign(entry_time=x.entry_time)))
    elif kind == "SL1":
        x = sl1.simulate(m, filtered(d15, "lux", bad), "di", "tp2")
        x = finish(x, signal_rv(m, d15, x))
    elif kind == "SL1 touch":
        x = sl1.simulate(m, d15 if bad is None else d15.assign(block=bad(d15.rv)), "di", "tp2")
        x = finish(x, signal_rv(m, d15, x, True))
    else:
        a, b = together(m, filtered(d5, "dip", bad), filtered(d15, "lux", bad))
        x = pd.concat([finish(a, signal_rv(m, d5, a)), finish(b, signal_rv(m, d15, b))])
    return kind, name, x


def spans(x: pd.DataFrame):
    for span, (a, b) in SPANS.items():
        yield span, x[(x.when >= a) & (x.when < b)]


def main(folder: str) -> None:
    global D5, D15
    load_m1()
    pd.set_option("display.width", 250, "display.max_columns", 40, "display.max_rows", 500)
    kinds = ("Trend", "SL1", "SL1 touch", "both")
    more = {f"{n} {a}": (lambda v, f=FILTERS[n], a=a: f(v, a)) for n in ("skip high", "only high") for a in (1.25, 2.0)}
    more |= {f"skip low {a}": (lambda v, a=a: FILTERS["skip low"](v, a)) for a in (0.8, 1.25)}
    D5, D15 = prepare(folder)
    print("candles with a relative volume: 5m", round(D5.rv.notna().mean(), 3), "15m", round(D15.rv.notna().mean(), 3))
    tables, splits, thirds, now = [], [], [], {}
    # the workers are forked, so they see the prepared candles and the filters
    jobs = [(k, n) for k in kinds for n in (*FILTERS, *more)]
    with ProcessPoolExecutor(4, mp_context=FORK, initializer=ready, initargs=(FILTERS | more,)) as pool:
        for kind, name, x in pool.map(named, jobs):
            tables += [{"bot": kind, "version": name, "span": s, **summary(y)} for s, y in spans(x)]
            if name == "now":
                now[kind] = x
    for kind in kinds[:3]:
        for name, bad in list(FILTERS.items())[1:]:
            splits += [{"bot": kind, "version": name, "span": s, **gap(y.r[bad(y.rv)], y.r[~bad(y.rv)])} for s, y in spans(now[kind])]
        x = now[kind].dropna(subset="rv")
        cut = x.rv.quantile([1 / 3, 2 / 3]).round(2).tolist()
        for s, y in spans(x):
            group = np.digitize(y.rv, cut)
            thirds += [{"bot": kind, "span": s, "rv": n, **summary(y[group == g]), "avg r": round(y.r[group == g].mean(), 3)}
                       for g, n in enumerate((f"under {cut[0]}", "middle", f"over {cut[1]}"))]
    t = pd.DataFrame(tables)
    print("\nVERSIONS\n", t[t.version.isin(FILTERS)].to_string(index=False))
    print("\nOTHER LIMITS, PF\n", t[~t.version.isin(list(FILTERS)[1:])].pivot(index=["bot", "version"], columns="span", values="PF").to_string())
    print("\nREMOVED AGAINST KEPT, trades of the present rule\n", pd.DataFrame(splits).to_string(index=False))
    print("\nTHIRDS\n", pd.DataFrame(thirds).to_string(index=False))
    D5, D15 = prepare(folder, limit=False)
    rows = []
    with ProcessPoolExecutor(3, mp_context=FORK, initializer=ready, initargs=(FILTERS,)) as pool:
        for kind, _, x in pool.map(named, [(k, "now") for k in kinds[:3]]):
            x = x.dropna(subset="rv")
            for s, y in spans(x):
                rows += [{"bot": kind, "version": n, "span": s, "cost": c, **gap(y[c][bad(y.rv)], y[c][~bad(y.rv)])} for n, bad in list(FILTERS.items())[1:] for c in ("r", "free")]
    print("\nALL SIGNALS WITHOUT THE COST LIMIT\n", pd.DataFrame(rows).to_string(index=False))


def ready(filters: dict) -> None:
    global KNOWN
    KNOWN = filters


def named(job: tuple) -> tuple:
    return run((*job, KNOWN[job[1]]))


if __name__ == "__main__":
    import multiprocessing
    FORK = multiprocessing.get_context("fork")
    main(sys.argv[1])
