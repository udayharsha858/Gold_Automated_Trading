"""Test the rules in docs/entry_momentum_test_plan.md. python -m goldbot.entry_momentum [versions]"""
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from . import levels_filter as sl1, luxlayout as lux
from .confluence import HOLD, confirmed, results
from .data import load
from .levels import NONE, STOP, first, setups
from .managed_against import Manager, challenge, five_alone, path, summary
from .one_trade import together
from .partial_exit import SPANS
from .points import load_m1
from .spread_stop import cheap

VERSIONS, LIMIT, CANDLES = ("v1.50", "momentum", "both", "wait", "momentum, 5m only"), 30, 12     # the last one was added after the results
COST, SHARE = 0.48, 0.08


def against(d: pd.DataFrame, strong: np.ndarray | None = None) -> np.ndarray:
    """The side of the strong momentum: +1 is against sells, -1 against buys. With `strong`, only where the trend is strong on that side too."""
    side = np.where(d.rsi > 100 - LIMIT, 1, np.where(d.rsi < LIMIT, -1, 0))
    return side if strong is None else np.where(strong & (d.way == side), side, 0)


def wait_dip(d: pd.DataFrame) -> np.ndarray:
    """Moves each 5m signal to the first of the next candles at which momentum has turned its way."""
    dip, way, r, day = (d[k].to_numpy() for k in ("dip", "way", "rsi", "day"))
    out = np.zeros(len(d), int)
    for i in np.flatnonzero(dip):
        s = dip[i]
        k = np.arange(i + 1, min(i + 1 + CANDLES, len(d)))
        ok = ((r[k] - r[i]) * s > 0) & (way[k] == s) & (day[k] == day[i])
        if ok.any():
            out[k[ok.argmax()]] = s
    return out


def wait_sl1(rsi: np.ndarray):
    """An entry for SL1: after the touch, at the market once momentum has turned."""
    def enter(m: dict, d: dict, i: int, s: int, j: int, last: int):
        t, o, h, l = (m[k] for k in ("t", "open", "high", "low"))
        ends, support, e, D = d["end"], d["support"], d["close"][i], float(d["R"][i])
        good, bad = (h, l) if s == 1 else (l, h)
        stop, tp1, tp2, level = e - s * STOP * D, e + s * D, e + 2 * s * D, e - s * D
        a, b = first((bad[j:last] - level) * s <= 0), first((good[j:last] - tp1) * s >= 0)
        if a > b or a == NONE:
            return j + min(b, last - j), None
        touch = j + a
        out = min(first((bad[touch:last] - stop) * s <= 0), first((good[touch + 1:last] - tp1) * s >= 0) + 1, last - touch) + touch
        start = int(np.searchsorted(ends, t[touch], side="right"))                    # the candle of the touch
        k = np.arange(start + 1, np.searchsorted(ends, t[out], side="right"))
        ok = ((rsi[k] - rsi[start]) * s > 0) & (support[k] != -s)
        if not ok.any():
            return out + 1, None
        at = int(np.searchsorted(t, ends[k[ok.argmax()]]))
        p = o[at]
        R = (p - stop) * s
        if at >= out or R * SHARE < COST or (tp1 - p) * s <= 0:
            return at + 1, None
        begin = max(at, int(np.searchsorted(t, t[at] + HOLD)))
        lost, goal = first((bad[at:last + 1] - stop) * s <= 0) + at, first((good[begin:last + 1] - tp2) * s >= 0) + begin
        if lost <= goal and lost < NONE:
            x, why, limit, price = lost, "stop beyond SL2", False, (min if s == 1 else max)(o[lost], stop)
        elif goal < NONE:
            x, why, limit, price = goal, "TP2", True, tp2
        else:
            x, why, limit, price = last, "too old", False, m["close"][last]
        best = max(0.0, ((good[at:x] - p) * s).max()) if x > at else 0.0
        return x + 1, (m["utc"][at], m["utc"][x], d["day"][i], s, p, price, R, limit, best, why, int(t[x] - t[at]), i)
    return enter


def alone(m: dict, d: pd.DataFrame, manage: Manager, enter=None) -> pd.DataFrame:
    a, free, rows = sl1.arrays(d), 0, []
    for i, s, j, last in setups(m, d, "lux", True):
        if j >= free:
            free, row = enter(m, a, i, s, j, last) if enter else sl1.one(m, a, i, s, j, last, "di", "tp2")
            if row:
                free, row = manage(row, last)
                rows.append(row)
    return pd.DataFrame(rows, columns=sl1.COLUMNS)


def build(d5: pd.DataFrame, d15: pd.DataFrame, strong5: np.ndarray, strong15: np.ndarray, version: str) -> tuple:
    """The candles of both bots with the version's entry check, and the entry of SL1 if it is not the waiting order."""
    enter = None
    if version == "momentum":
        d5 = d5.assign(dip=np.where(against(d5) == -d5.dip, 0, d5.dip))
        d15 = d15.assign(trend=against(d15))
    elif version == "momentum, 5m only":
        d5 = d5.assign(dip=np.where(against(d5) == -d5.dip, 0, d5.dip))
    elif version == "both":
        d5 = d5.assign(dip=np.where((against(d5) == -d5.dip) | ~strong5, 0, d5.dip))
        d15 = d15.assign(trend=against(d15, strong15))
    elif version == "wait":
        d5, enter = d5.assign(dip=wait_dip(d5)), wait_sl1(d15.rsi.to_numpy())
    return cheap(d5, "dip", d5.R), cheap(d15, "lux", (STOP - 1) * d15.R), enter


def run(version: str) -> tuple:
    m, bars = load_m1(), load()
    d5, d15 = lux.features(bars, 300), sl1.lines(lux.features(bars, 900), level=25)
    strong5, strong15 = (confirmed(bars, d.end.to_numpy())[1] for d in (d5, d15))
    d5, d15, enter = build(d5, d15, strong5, strong15, version)
    one, two = (Manager(m, d15, strong15, "half risk") for _ in range(2))
    single, five = one.add(alone(m, d15, one, enter)), five_alone(m, d5, None)
    trend, touch = together(m, d5, d15, manage=two, enter=enter)
    trend = trend.assign(r=results(trend, "bright")[0], part_time=0, part_r=0.0, weight=1.0, trend=1)
    both = pd.concat([trend, two.add(touch)]).sort_values("entry_time").reset_index(drop=True)
    rows, accounts = [], []
    for bots, x in (("SL1 alone", single), ("5m alone", five), ("both bots", both)):
        when = pd.to_datetime(x.entry_time, unit="s")
        rows += [{"bots": bots, "span": span, "version": version, **summary(x[(when >= a) & (when < b)])} for span, (a, b) in SPANS.items()]
        accounts += [{"bots": bots, "version": version, "start": s, "limits": n, "end": e} for s, n, e in challenge(*path(bars, x))]
    if version != "v1.50":
        return rows, accounts, []
    # the present trades that each check would leave out, at full size
    left = []
    for bots, x, d, strong in (("SL1", single, d15, strong15), ("5m", five, d5, strong5)):
        t = m["t"][np.searchsorted(m["utc"], x.entry_time)]
        k = np.searchsorted(d.end.to_numpy(), t, side="right") - 1
        s, r, when = x.side.to_numpy(), (x.r / x.weight).to_numpy(), pd.to_datetime(x.entry_time, unit="s")
        hot = against(d)[k] == -s
        weak = ~strong[k] if bots == "5m" else None
        for name, out in (("momentum", hot), ("both", hot | weak if bots == "5m" else against(d, strong)[k] == -s)):
            for span, (a, b) in SPANS.items():
                w = np.asarray((when >= a) & (when < b))
                u, v = r[w & out], r[w & ~out]
                se = (u.var(ddof=1) / len(u) + v.var(ddof=1) / len(v)) ** 0.5 if min(len(u), len(v)) > 4 else np.nan
                left.append({"bot": bots, "check": name, "span": span, "left out": len(u), "avg R left out": round(u.mean(), 3) if len(u) else None, "kept": len(v), "avg R kept": round(v.mean(), 3), "t": round((v.mean() - u.mean()) / se, 2) if len(u) > 4 else None})
    return rows, accounts, left


def main() -> None:
    load_m1()
    with ProcessPoolExecutor(4) as pool:
        rows, accounts, left = (pd.DataFrame(sum(v, [])) for v in zip(*pool.map(run, sys.argv[1:] or VERSIONS)))
    pd.set_option("display.width", 260, "display.max_columns", 40, "display.max_rows", 500)
    print(rows.sort_values(["bots", "span"], kind="stable").to_string(index=False))
    print("\nLEFT OUT AGAINST KEPT\n", left.to_string(index=False))
    for name, a, b in (("all", "2009", "2027"), ("2022-2026", "2022", "2027")):
        y = accounts[(accounts.start >= a) & (accounts.start < b)]
        print("\nACCOUNTS started", name, "\n", y.groupby(["bots", "limits", "version", "end"], sort=False).size().unstack(fill_value=0).sort_index(level=[0, 1], sort_remaining=False).to_string())


if __name__ == "__main__":
    main()
