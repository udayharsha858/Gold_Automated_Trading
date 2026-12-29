"""Test the rules in docs/points_test_plan.md. python -m goldbot.points [results.csv]

Needs the HistData zips in data/raw: trades are followed on 1-minute prices.
"""
import sys
import zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from .data import RAW, decode, load
from .scalping import PERIODS, TIMEFRAMES, between, prepare, score, score_days

M1 = Path("data/xauusd_m1.npz")
ENTRIES = ("retest", "pullback", "fibonacci", "engulfing", "sweep", "ema_cross", "random")
EXITS = ("fixed", "hold")
SIZES = {"$10/$15": (10.0, False), "0.25%/0.375%": (0.0025, True), "$1/$1.50": (1.0, False)}
COVER = 0.50        # a held trade's stop is at least this far in profit
FLAT = 23 * 60 + 30


def minutes(bars: pd.DataFrame) -> dict:
    server = (bars.index.tz_convert("America/New_York").tz_localize(None) + pd.Timedelta(hours=7)).as_unit("s")
    return {"t": server.asi8, "utc": bars.index.as_unit("s").asi8, **{k: bars[k].to_numpy() for k in ("open", "high", "low", "close")}}


def load_m1() -> dict:
    if not M1.exists():
        frames = []
        for path in sorted(RAW.glob("*.zip")):
            with zipfile.ZipFile(path) as z:
                frames += [decode(z.read(n)) for n in z.namelist() if n.endswith(".csv")]
        m1 = pd.concat(frames)
        np.savez(M1, **minutes(m1[~m1.index.duplicated()].sort_index()))
    with np.load(M1) as f:
        return {k: f[k] for k in f.files}


def retest(d: pd.DataFrame) -> np.ndarray:
    side = np.zeros(len(d), int)
    for s, level_, near in ((1, d.top, d.low), (-1, d.bottom, d.high)):
        lv, c, x = (level_ * s).to_numpy(), (d.close * s).to_numpy(), (near * s).to_numpy()
        level, age = np.nan, 99
        for i in range(1, len(d)):
            age += 1
            if age <= 12 and x[i] <= level:         # back at the broken level
                if c[i] > level:
                    side[i] = s
                age = 99
            elif c[i] > lv[i] and age > 12:         # a new breakout; one already waiting keeps its level
                level, age = lv[i], 0
    return side


def fibonacci(d: pd.DataFrame, n: int = 40) -> np.ndarray:
    side = np.zeros(len(d), int)
    view = np.lib.stride_tricks.sliding_window_view
    atr = d.atr.to_numpy()[n - 1:]
    for s, up, down in ((1, d.high, d.low), (-1, -d.low, -d.high)):
        hi, lo = view(up.to_numpy(), n), view(down.to_numpy(), n)
        top_at = hi.argmax(axis=1)
        top = hi.max(axis=1)
        before = np.where(np.arange(n) <= top_at[:, None], lo, np.inf).min(axis=1)     # the low the swing started from
        size = top - before
        now, candle = lo[:, -1], ((d.close - d.open) * s).to_numpy()[n - 1:]
        ok = (size >= 3 * atr) & (top_at < n - 1) & (now <= top - 0.5 * size) & (now >= top - 0.618 * size) & (candle > 0)
        side[n - 1:][ok] = s
    return side


def signals(d: pd.DataFrame, entry: str) -> pd.Series:
    """+1, -1 or 0 at each candle's close."""
    c, o = d.close, d.open
    ema = lambda n: c.ewm(span=n, adjust=False).mean()
    side = pd.Series(0, index=d.index)
    if entry == "retest":
        side[:] = retest(d)
    elif entry == "fibonacci":
        side[:] = fibonacci(d)
    elif entry == "pullback":
        fast, slow = ema(20), ema(50)
        side = side.mask((fast > slow) & (d.low <= fast) & (c > fast) & (c > o), 1)
        side = side.mask((fast < slow) & (d.high >= fast) & (c < fast) & (c < o), -1)
    elif entry == "engulfing":
        po, pc, big = o.shift(), c.shift(), (c - o).abs() >= d.atr / 2
        side = side.mask(big & (pc < po) & (o <= pc) & (c >= po) & (c > o), 1).mask(big & (pc > po) & (o >= pc) & (c <= po) & (c < o), -1)
    elif entry == "sweep":
        side = side.mask((d.low < d.bottom) & (c > d.bottom), 1).mask((d.high > d.top) & (c < d.top), -1)
    elif entry == "ema_cross":
        up = ema(9) > ema(21)
        side = side.mask(up & ~up.shift(fill_value=True), 1).mask(~up & up.shift(fill_value=False), -1)
    elif entry == "random":
        side = pd.Series(np.where(np.random.default_rng(1).random(len(d)) < 0.05, d.trend, 0), index=d.index)
    else:
        raise ValueError(entry)
    return side.where((side == d.trend) & between(d, 10, 23) & d.atr.notna(), 0).astype(int)


def follow(m: dict, j: int, last: int, side: int, risk: float, hold: bool) -> tuple[int, float, bool]:
    """One trade from the open of minute j, closed by the end of minute `last`. Returns exit minute, price, limit fill."""
    entry = m["open"][j]
    # Everything below is profit per ounce, so buys and sells read the same
    o, c = ((m[k][j:last + 1] - entry) * side for k in ("open", "close"))
    good, bad = ((m[k][j:last + 1] - entry) * side for k in (("high", "low") if side == 1 else ("low", "high")))
    goal = risk if hold else 1.5 * risk
    stopped, reached = bad <= -risk, good >= goal
    a = int(stopped.argmax()) if stopped.any() else len(o)
    b = int(reached.argmax()) if reached.any() else len(o)
    price = lambda x: entry + side * x
    if a == b == len(o):
        return last, price(c[-1]), False
    if a <= b:                                  # the stop counts first when one minute touches both
        return j + a, price(min(o[a], -risk)), False
    if not hold:
        return j + b, price(goal), True
    # +10 reached: watch the rest of that 5-minute candle, then hold or close
    five = m["t"][j:last + 1] // 300
    end = int(np.searchsorted(five, five[b], side="right")) - 1
    if stopped[b:end + 1].any():
        k = b + int(stopped[b:end + 1].argmax())
        return j + k, price(min(o[k], -risk)), False
    start = int(np.searchsorted(five, five[b]))
    if end == len(o) - 1 or not (c[end] >= risk and c[end] > o[start]):
        return j + end, price(c[end]), False
    stop = max(COVER, good[:end + 1].max() - risk)
    while True:
        first = end + 1
        end = int(np.searchsorted(five, five[first], side="right")) - 1
        hit = bad[first:end + 1] <= stop
        if hit.any():
            k = first + int(hit.argmax())
            return j + k, price(min(o[k], stop)), False
        if end == len(o) - 1:
            return last, price(c[-1]), False
        stop = max(stop, good[first:end + 1].max() - risk)


def simulate(m: dict, d: pd.DataFrame, side: pd.Series, size: float, scaled: bool, hold: bool) -> pd.DataFrame:
    t, picked = m["t"], side[side != 0]
    ends = pd.DatetimeIndex(d.ends[side != 0]).as_unit("s").asi8
    free, rows = 0, []
    for j, end, s in zip(np.searchsorted(t, ends), ends, picked):
        if j < free or j >= len(t) or t[j] - end > 300:         # still in a trade, or the market is closed
            continue
        last = int(np.searchsorted(t, t[j] // 86400 * 86400 + FLAT * 60)) - 1
        if last <= j:
            continue
        risk = size * m["open"][j] if scaled else size
        i, exit_, limit = follow(m, j, last, s, risk, hold)
        best = ((m["high"][j:i].max() - m["open"][j]) if s == 1 else (m["open"][j] - m["low"][j:i].min())) if i > j else 0.0
        rows.append((m["utc"][j], m["utc"][i], s, m["open"][j], exit_, risk, limit, best))
        free = i + 1
    x = pd.DataFrame(rows, columns=["entry_time", "exit_time", "side", "entry", "exit", "risk", "limit_fill", "best"])
    for k in ("entry_time", "exit_time"):
        x[k] = pd.to_datetime(x[k], unit="s", utc=True)
    return x


def rate(x: pd.DataFrame, chosen: bool) -> dict:
    free, normal, double, days = score(x, 0), score(x, 1), score(x, 2), score_days(x, 0.03)
    cost = 0.30 + 0.10 * np.where(x.limit_fill, 1, 2)
    return {"trades": len(x), "win%": round(((x.exit - x.entry) * x.side > cost).mean() * 100, 1), "pf_free": free["pf"],
            "t_free": free["t"], "pf": normal["pf"], "pf_double": double["pf"], "t": normal["t"], "return": round(days["return"], 1),
            "max_dd": round(days["max_dd"], 1), "days": days["days"], "capped": days["capped"],
            "passes": bool(normal["pf"] >= 1.10 and double["pf"] > 1 and normal["t"] >= (3.0 if chosen else 1.7) and len(x) >= 300)}


def test(job: tuple[str, str]) -> list[dict]:
    name, entry = job
    m, d = load_m1(), prepare(load(), TIMEFRAMES[name])
    side, rows = signals(d, entry), []
    for size, (points, scaled) in SIZES.items():
        for exit_ in EXITS:
            trades = simulate(m, d, side, points, scaled, exit_ == "hold")
            for period, (a, b) in {**PERIODS, "2026 only": ("2026-01-01", "2027-01-01")}.items():
                x = trades[(trades.entry_time >= pd.Timestamp(a, tz="UTC")) & (trades.entry_time < pd.Timestamp(b, tz="UTC"))]
                rows.append({"size": size, "period": period, "entry": entry, "tf": name, "exit": exit_,
                             **rate(x, period.startswith("choose"))})
    return rows


def main() -> None:
    load_m1()
    with ProcessPoolExecutor(4) as pool:
        table = pd.DataFrame(sum(pool.map(test, [(n, e) for n in TIMEFRAMES for e in ENTRIES]), []))
    pd.set_option("display.width", 250)
    for (size, period), x in table.groupby(["size", "period"], sort=False):
        print(f"\n{size}, {period}\n{x.drop(columns=['size', 'period']).to_string(index=False)}")
    if len(sys.argv) > 1:
        table.to_csv(sys.argv[1], index=False)


if __name__ == "__main__":
    main()
