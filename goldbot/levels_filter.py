"""Test the rules in docs/sl1_filter_test_plan.md. python -m goldbot.levels_filter [results.csv]"""
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from .confluence import COSTS, COVER, HOLD, rsi
from .data import load
from .levels import NONE, STOP, first, setups
from .luxlayout import features, rate
from .points import load_m1
from .scalp_v2 import CHARTS, PERIODS

ENTRIES, EXITS = ("plain", "di", "cross", "cross_di"), ("tp1", "tp2", "trend")
LEVEL, NEAR = 22, 0.5      # the demo uses level 25, picked by Uday from docs/sl1_filter_analysis.md


def lines(d: pd.DataFrame, n: int = 14, level: float = LEVEL) -> pd.DataFrame:
    """The side that ADX and the DI lines support, and RSI crosses of its average, as on Uday's layout."""
    up, down = d.high.diff(), -d.low.diff()
    before = d.close.shift()
    tr = np.maximum(d.high, before) - np.minimum(d.low, before)
    smooth = lambda x: x.fillna(0).ewm(alpha=1 / n, adjust=False).mean()
    plus, minus = (100 * smooth(x) / smooth(tr) for x in (up.where((up > down) & (up > 0), 0.0), down.where((down > up) & (down > 0), 0.0)))
    adx = (100 * (plus - minus).abs() / (plus + minus)).rolling(n).mean()
    r = pd.Series(rsi(d.close), index=d.index)
    over = np.sign(r - r.rolling(n).mean()).fillna(0)
    crossed = np.where((over > 0) & (over.shift() <= 0), 1, np.where((over < 0) & (over.shift() >= 0), -1, 0))
    return d.assign(plus=plus, minus=minus, adx=adx, rsi=r, support=np.where(adx >= level, np.sign(plus - minus), 0).astype(int), cross=crossed)


def one(m: dict, d: dict, i: int, s: int, j: int, last: int, entry: str, exit_: str, wider: tuple = (0.0, 0.0)):
    """Follow one signal. Returns the minute after which the next signal may start, and the trade or None."""
    t, o, h, l, c = (m[k] for k in ("t", "open", "high", "low", "close"))
    ends, close, support = d["end"], d["close"], d["support"]
    e, D = close[i], float(d["R"][i])
    good, bad = (h, l) if s == 1 else (l, h)
    stop, tp1, tp2, sl1 = e - s * (STOP * D + wider[0 if s == 1 else 1]), e + s * D, e + 2 * s * D, e - s * D
    a, b = first((bad[j:last] - sl1) * s <= 0), first((good[j:last] - tp1) * s >= 0)
    if a > b or a == NONE:
        return j + min(b, last - j), None
    at = j + a
    if entry in ("plain", "di"):
        k = np.searchsorted(ends, t[at], side="right") - 1            # last finished candle
        if entry == "di" and (-s in (support[k], d["trend"][k]) or "block" in d and d["block"][k]):
            return at + 1, None
        p, begin = (min if s == 1 else max)(o[at], sl1), at + 1
    else:
        out = min(first((bad[at:last] - stop) * s <= 0), first((good[at + 1:last] - tp1) * s >= 0) + 1, last - at) + at
        k = np.arange(np.searchsorted(ends, t[at], side="right"), np.searchsorted(ends, t[out], side="right"))
        ok = (d["cross"][k] == s) & ((close[k] - sl1) * s <= NEAR * D)
        if entry == "cross_di":
            ok &= support[k] != -s
        if not ok.any():
            return out + 1, None
        at = int(np.searchsorted(t, ends[k[ok.argmax()]]))
        p, begin = o[at], at
    if (p - stop) * s <= 0 or (tp1 - p) * s <= 0 or at >= last:
        return at + 1, None
    R = (p - stop) * s
    begin = max(begin, int(np.searchsorted(t, t[at] + HOLD)))
    lost = first((bad[at:last + 1] - stop) * s <= 0) + at
    goal = first((good[begin:last + 1] - (tp2 if exit_ == "tp2" else tp1)) * s >= 0) + begin
    if lost <= goal and lost < NONE:
        x, why, limit, price = lost, "stop beyond SL2", False, (min if s == 1 else max)(o[lost], stop)
    elif goal >= NONE:
        x, why, limit, price = last, "too old", False, c[last]
    elif exit_ != "trend" or support[np.searchsorted(ends, t[goal], side="right") - 1] != s:
        x, why, limit, price = goal, "TP2" if exit_ == "tp2" else "TP1", True, tp2 if exit_ == "tp2" else tp1
    else:
        safe = p + s * COVER
        back = first((bad[goal + 1:last + 1] - safe) * s <= 0) + goal + 1
        won = first((good[goal:last + 1] - tp2) * s >= 0) + goal
        x = min(back, won, last)
        why, limit, price = (("back to entry after TP1", False, (min if s == 1 else max)(o[x], safe)) if x == back
                             else ("TP2", True, tp2) if x == won else ("too old", False, c[last]))
    best = max(0.0, ((good[at:x] - p) * s).max()) if x > at else 0.0
    return x + 1, (m["utc"][at], m["utc"][x], d["day"][i], s, p, price, R, limit, best, why, int(t[x] - t[at]), i)


COLUMNS = ["entry_time", "exit_time", "day", "side", "entry", "exit", "R", "limit_out", "best", "why", "held", "signal"]


def arrays(d: pd.DataFrame) -> dict:
    """With a column `trend`, the "di" entry also takes the order away while that trend is against the trade; with a column `block`, while that is true."""
    out = {k: d[k].to_numpy() for k in ("end", "close", "R", "day", "support", "cross", "block") if k in d}
    return {**out, "trend": d.trend.to_numpy() if "trend" in d else np.zeros(len(d), int)}


def simulate(m: dict, d: pd.DataFrame, entry: str, exit_: str, wider: tuple = (0.0, 0.0)) -> pd.DataFrame:
    a, free, rows = arrays(d), 0, []
    for i, s, j, last in setups(m, d, "lux", True):
        if j >= free:
            free, row = one(m, a, i, s, j, last, entry, exit_, wider)
            rows += [row] if row else []
    return pd.DataFrame(rows, columns=COLUMNS)


def paired(m: dict, d: pd.DataFrame, exit_: str) -> pd.DataFrame:
    """The plain rule's own signals, each followed with every entry."""
    a, plain = arrays(d), simulate(m, d, "plain", exit_)
    wanted = {i: (s, j, last) for i, s, j, last in setups(m, d, "lux", True)}
    out = plain[["entry_time", "signal"]].assign(plain=plain.why)
    for entry in ENTRIES[1:]:
        out[entry] = [(lambda row: row[9] if row else "no trade")(one(m, a, i, *wanted[i], entry, exit_)[1]) for i in plain.signal]
    return out


def test(chart: str) -> tuple[list, list]:
    m, d, rows, pairs = load_m1(), lines(features(load(), CHARTS[chart])), [], []
    for exit_ in EXITS:
        for entry in ENTRIES:
            x = simulate(m, d, entry, exit_)
            when = pd.to_datetime(x.entry_time, unit="s")
            for period, (a, b) in PERIODS.items():
                calendar = np.unique(d.day[(d.index >= a) & (d.index < b)])
                calendar = calendar[pd.to_datetime(calendar, unit="D").dayofweek < 5]
                part = x[(when >= a) & (when < b)]
                rows += [{"entry": entry, "exit": exit_, "chart": chart, "period": period, "cost": cost, **rate(part, cost, len(calendar)),
                          "a_week": round(5 * len(part) / len(calendar), 1)} for cost in COSTS]
        x = paired(m, d, exit_)
        when = pd.to_datetime(x.entry_time, unit="s")
        for period in ("all", "2024-2026"):
            y = x[(when >= PERIODS[period][0]) & (when < PERIODS[period][1])]
            lost = y.plain == "stop beyond SL2"
            for entry in ENTRIES[1:]:
                pairs.append({"chart": chart, "exit": exit_, "period": period, "entry": entry, "SL2 losses": lost.sum(), "winners": (~lost).sum(),
                              "losses left out": (y[entry][lost] == "no trade").sum(), "winners left out": (y[entry][~lost] == "no trade").sum(),
                              "losses still lost": (y[entry][lost] == "stop beyond SL2").sum(), "winners now lost": (y[entry][~lost] == "stop beyond SL2").sum()})
    return rows, pairs


def main() -> None:
    load_m1()
    with ProcessPoolExecutor(2) as pool:
        table, pairs = (pd.DataFrame(sum(x, [])) for x in zip(*pool.map(test, CHARTS)))
    if len(sys.argv) > 1:
        table.to_csv(sys.argv[1], index=False)
        pairs.to_csv(sys.argv[1].replace(".csv", "_pairs.csv"), index=False)
    key = ["chart", "exit", "entry"]
    pf, t = (table.pivot(index=key, columns=["period", "cost"], values=v) for v in ("pf", "t"))
    ok = pd.Series(True, index=pf.index)
    for period, need in (("2009-2018", 3.4), ("2019-2026", 1.7)):
        ok &= (pf[(period, "bright")] >= 1.10) & (pf[(period, "double")] > 1) & (t[(period, "bright")] >= need)
    pd.set_option("display.width", 260, "display.max_columns", 60, "display.max_rows", 500)
    print("passed:", list(ok[ok].index))
    show = table[table.cost == "bright"]
    print(show.pivot(index=key, columns="period", values=["pf", "a_week"]).to_string())
    print(show[show.period.isin(["2024-2026", "all"])].pivot(index=key, columns="period", values=["trades", "win", "avg_win", "avg_loss", "avg_r", "t"]).to_string())
    print("no costs\n", table[(table.cost == "free") & (table.period == "all")].set_index(key)[["win", "pf", "t"]].to_string())
    print(pairs.to_string(index=False))


if __name__ == "__main__":
    main()
