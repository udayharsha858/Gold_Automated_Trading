"""Test the rules in docs/eq_pullback_test_plan.md. python -m goldbot.eq_pullback [volume.csv.gz]

The volume file holds 1- or 5-minute bars: a UTC time column first, then the volume."""
import sys
from concurrent.futures import ProcessPoolExecutor
from itertools import product

import numpy as np
import pandas as pd

from . import levels_filter as sl1, luxlayout as lux
from .confluence import FLAT, HOLD, OPEN, SHUT, pivots, results
from .data import load
from .movement import true_range
from .points import load_m1
from .scalp_v2 import CHARTS
from .spread_stop import cheap

SETUPS, LEVELS, TRENDS = ("choch", "eq", "swept"), (0.5, 0.618), (False, True)
BACK, WAIT, PER_DAY, EXTENSION, COST, SHARE = 48, 24, 5, 0.272, 0.48, 0.08
SPANS = {"2009-2021": ("2009", "2022"), "2022-2026": ("2022", "2027"), "2026": ("2026", "2027"), "all": ("2009", "2027")}
FAR = -10 ** 9
COLUMNS = ["entry_time", "exit_time", "day", "side", "entry", "exit", "R", "limit_out", "why", "quiet"]


def equal_lows(l: np.ndarray, atr: np.ndarray, n: int = 3) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """For each candle: when equal lows were last found, when they were last swept, and whether a pair still stands."""
    found, before, level, made, swept = pivots(l, n), np.nan, np.nan, FAR, FAR
    out = np.empty((3, len(l)), int)
    for i in range(len(l)):
        if l[i] < level:
            swept, level = i, np.nan
        if found[i]:
            now = l[i - n]
            if abs(now - before) <= 0.1 * atr[i] and l[i - n + 1:i + 1].min() >= min(now, before):
                level, made = min(now, before), i
            before = now
        out[:, i] = made, swept, level == level
    return out[0], out[1], out[2] > 0


def turns(h: np.ndarray, l: np.ndarray, c: np.ndarray, n: int = 8) -> list:
    """Each CHoCH as in confluence.structure: candle, side, and the candle of the swing that was broken."""
    tops, bottoms, out, top, bottom, way, a, b = pivots(-h, n), pivots(l, n), [], np.inf, -np.inf, 0, 0, 0
    for i in range(len(c)):
        if tops[i]:
            top, a = h[i - n], i - n
        if bottoms[i]:
            bottom, b = l[i - n], i - n
        s = 1 if c[i] > top else -1 if c[i] < bottom else 0
        if s:
            if way == -s:
                out.append((i, s, a if s == 1 else b))
            way = s
            top, bottom = (np.inf, bottom) if s == 1 else (top, -np.inf)
    return out


def marks(d: pd.DataFrame) -> dict:
    """The signs that every version shares. A sell is a buy with the prices turned upside down."""
    h, l, c = (d[k].to_numpy() for k in ("high", "low", "close"))
    atr = true_range(d.high, d.low, d.close).rolling(14).mean().to_numpy()
    sides = {1: (h, l), -1: (-l, -h)}
    return {"atr": atr, "sides": sides, "turns": turns(h, l, c), "equal": {s: equal_lows(v[1], atr) for s, v in sides.items()}}


def touches(m: dict, d: pd.DataFrame, setup: str, level: float, trend: bool, marked: dict | None = None) -> list:
    """Each setup's first touch of its Fibonacci level: minute, side, price, stop, target, last minute, day, and whether the pullback was on lower volume."""
    t, ends, day, way = m["t"], *(d[k].to_numpy() for k in ("end", "day", "way"))
    marked = marked or marks(d)
    atr, changes, equal = marked["atr"], marked["turns"], marked["equal"]
    prices = {1: (m["open"], m["low"]), -1: (-m["open"], -m["high"])}
    volume = d.volume.to_numpy() if "volume" in d else np.full(len(d), np.nan)
    starts, out = np.append(np.searchsorted(t, ends), len(t)), []
    for at, (i, s, swing) in enumerate(changes):
        made, swept, _ = (v[i] for v in equal[s])
        if i < 400 or setup != "choch" and i - swept >= BACK and (setup == "swept" or i - made >= BACK) or trend and way[i] != s:
            continue
        (high, low), (o, down) = marked["sides"][s], prices[s]
        until = min(i + WAIT, len(d) - 1, changes[at + 1][0] if at + 1 < len(changes) else len(d))
        first = swing + int(low[swing:i + 1].argmin())
        base = low[first]
        stop = base - 0.1 * atr[i]
        for k in range(i, until):                                       # candle k is finished, the order waits during candle k + 1
            top = first + int(high[first:k + 1].argmax())
            size = high[top] - base
            want = high[top] - level * size
            a, b = starts[k], starts[k + 1]
            hit = down[a:b] <= want
            if not hit.any():
                continue
            j = a + int(hit.argmax())
            clock = (t[j] - t[j] // 86400 * 86400) // 60
            last = int(np.searchsorted(t, t[j] // 86400 * 86400 + FLAT * 60)) - 1
            p = min(o[j], want)
            if OPEN <= clock <= SHUT and last > j and p > stop:
                quiet = k > top and volume[top + 1:k + 1].mean() < volume[first:top + 1].mean()
                known = not np.isnan(volume[first:k + 1]).any()
                out.append((j, s, p, stop, high[top] + EXTENSION * size, last, t[j] // 86400, bool(quiet) if known else None))
            break
    return sorted(out, key=lambda v: v[0])


def simulate(m: dict, found: list, skip: bool = True, volume: bool = False) -> pd.DataFrame:
    t, free, today, count, rows = m["t"], 0, None, 0, []
    prices = {1: (m["open"], m["high"], m["low"]), -1: (-m["open"], -m["low"], -m["high"])}
    for j, s, p, stop, goal, last, day, quiet in found:
        if day != today:
            today, count = day, 0
        if j < free or count >= PER_DAY or skip and p - stop < COST / SHARE or volume and not quiet:
            continue
        o, good, bad = prices[s]
        lost = bad[j:last + 1] <= stop
        won = (good[j:last + 1] >= goal) & (t[j:last + 1] >= t[j] + HOLD)
        a, b = (int(v.argmax()) if v.any() else 10 ** 9 for v in (lost, won))
        if a <= b and a < 10 ** 9:
            x, why = j + a, "stop"
            price = stop if a == 0 else min(o[x], stop)
        elif b < 10 ** 9:
            x, price, why = j + b, goal, "target"
        else:
            x, price, why = last, s * m["close"][last], "end of day"
        rows.append((m["utc"][j], m["utc"][x], day, s, s * p, s * price, p - stop, why == "target", why, quiet))
        count, free = count + 1, x + 1
    return pd.DataFrame(rows, columns=COLUMNS)


def rate(x: pd.DataFrame, months: float, risk: float = 0.5) -> dict:
    if len(x) < 2:
        return {"trades": len(x)}
    r, double, free = (results(x, k)[0] for k in ("bright", "double", "free"))
    pf = lambda v: round(v[v > 0].sum() / -v[v <= 0].sum(), 2) if (v <= 0).any() else np.inf
    total = np.cumsum(r) * risk
    return {"trades": len(x), "a month": round(len(x) / months, 1), "won_%": round((r > 0).mean() * 100), "PF": pf(r), "PF double": pf(double), "PF free": pf(free),
            "t": round(r.mean() / r.std(ddof=1) * len(r) ** 0.5, 1), "total_%": round(total[-1], 1), "fall_%": round((np.maximum(np.maximum.accumulate(total), 0) - total).max(), 1)}


def spans(x: pd.DataFrame, begin: pd.Timestamp, stop: pd.Timestamp) -> list:
    when, out = pd.to_datetime(x.entry_time, unit="s"), []
    for name, (a, b) in SPANS.items():
        a, b = max(pd.Timestamp(a), begin), min(pd.Timestamp(b), stop)
        if a < b:
            out.append({"span": name, **rate(x[(when >= a) & (when < b)], (b - a).days / 30.44)})
    return out


def add_volume(d: pd.DataFrame, path: str, seconds: int) -> pd.DataFrame:
    v = pd.read_csv(path, index_col=0)
    ends = (pd.to_datetime(v.index, utc=True).tz_convert("America/New_York").tz_localize(None) + pd.Timedelta(hours=7)).as_unit("s").asi8 // seconds * seconds + seconds
    return d.assign(volume=v.iloc[:, 0].groupby(ends).sum().reindex(d.end).to_numpy())


def present(m: dict, bars: pd.DataFrame) -> pd.DataFrame:
    """The demo bots' trades (each bot alone, 8% cost limit), split by equal lows near the signal."""
    rows = []
    for name, seconds in (("Trend", 300), ("SL1", 900)):
        d = lux.features(bars, seconds)
        d = cheap(d, "dip", d.R) if name == "Trend" else cheap(sl1.lines(d, level=25), "lux", 1.1 * d.R)
        x = lux.simulate(m, d, "dip", "move") if name == "Trend" else sl1.simulate(m, d, "di", "tp2")
        atr = true_range(d.high, d.low, d.close).rolling(14).mean().to_numpy()
        tags = {s: equal_lows(v, atr) for s, v in ((1, d.low.to_numpy()), (-1, -d.high.to_numpy()))}
        signal = d["dip" if name == "Trend" else "lux"].to_numpy()
        on = {s: np.flatnonzero(signal == s) for s in (1, -1)}
        clock = m["t"][np.searchsorted(m["utc"], x.entry_time)]
        at = [on[s][np.searchsorted(d.end.to_numpy()[on[s]], c, side="right") - 1] for s, c in zip(x.side, clock)]
        x["swept"] = [i - tags[s][1][i] < 12 for i, s in zip(at, x.side)]
        x["stands"] = [tags[s][2][i] for i, s in zip(at, x.side)]
        when = pd.to_datetime(x.entry_time, unit="s")
        for since, split, value in product(("2009", "2022", "2026"), ("swept", "stands"), (True, False)):
            y = x[(when >= since) & (x[split] == value)]
            rows.append({"bot": name, "since": since, "split": split, "is": value, **rate(y, 1)})
    return pd.DataFrame(rows).drop(columns="a month")


def test(chart: str, path: str | None) -> list:
    m, d, rows = load_m1(), lux.features(load(), CHARTS[chart]), []
    begin, stop = pd.Timestamp("2009-08-01"), pd.Timestamp("2026-11-14")
    if path:
        d = add_volume(d, path, CHARTS[chart])
    marked = marks(d)
    for setup, level, trend in product(SETUPS, LEVELS, TRENDS):
        found = touches(m, d, setup, level, trend, marked)
        for skip, volume in product((True, False), (False, True) if path else (False,)):
            x = simulate(m, found, skip, volume)
            rows += [{"chart": chart, "setup": setup, "fib": level, "trend": trend, "skip": skip, "volume": volume, **v} for v in spans(x, begin, stop)]
    return rows


def main() -> None:
    m, path = load_m1(), sys.argv[1] if len(sys.argv) > 1 else None
    with ProcessPoolExecutor(3) as pool:
        bots = pool.submit(present, m, load())
        table = pd.DataFrame(sum(pool.map(test, CHARTS, [path] * 2), []))
        bots = bots.result()
    pd.set_option("display.width", 250, "display.max_columns", 40, "display.max_rows", 1000)
    for (skip, span), x in table.groupby(["skip", "span"], sort=False):
        print(f"\ncost skip {skip}, {span}\n{x.drop(columns=['skip', 'span']).to_string(index=False)}")
    print("\npresent bots\n", bots.to_string(index=False))


if __name__ == "__main__":
    main()
