"""Test the rules in docs/scalp_v2_test_plan.md. python -m goldbot.scalp_v2 [results.csv]

Prices are bids. Times are server time (New York plus 7 hours).
"""
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from .data import load
from .movement import true_range
from .points import load_m1
from .trend import signal_bars

ENTRIES = ("day_break", "open_range", "sweep", "pullback_limit", "dip_limit", "random")
EXITS = ("plain", "movement")
CHARTS = {"5m": 300, "15m": 900}
COSTS = {"oanda": (0.13, 0.10), "usual": (0.30, 0.10), "double": (0.60, 0.20)}     # spread, slippage per market or stop fill
WINDOWS = ((10 * 60, 13 * 60), (15 * 60, 19 * 60))
FLAT = 23 * 60 + 30
STOP, TARGET, DIP, COVER, PAST = 0.25, 0.50, 0.15, 0.50, 0.05
PERIODS = {"2009-2018": ("2009-08-01", "2019-01-01"), "2019-2026": ("2019-01-01", "2027-01-01"),
           "2024-2026": ("2024-01-01", "2027-01-01"), "2026": ("2026-01-01", "2027-01-01"), "all": ("2009-08-01", "2027-01-01")}


def trail_side(close: np.ndarray, atr: np.ndarray, mult: float = 3.0) -> np.ndarray:
    """+1 above a trailing stop that follows the closes, -1 below it."""
    way, level, out = 0, np.nan, np.zeros(len(close), int)
    for i, (c, a) in enumerate(zip(close, atr)):
        if np.isnan(a):
            continue
        if way == 0:
            way, level = 1, c - mult * a
        elif (c - level) * way < 0:
            way = -way
            level = c - way * mult * a
        else:
            level = max(level, c - mult * a) if way == 1 else min(level, c + mult * a)
        out[i] = way
    return out


def prepare(bars: pd.DataFrame, seconds: int) -> pd.DataFrame:
    d, _ = signal_bars(bars, f"{seconds // 60}min")
    ends = d.index + pd.Timedelta(seconds=seconds)
    d["end"] = ends.as_unit("s").asi8
    d["day"] = d.index.as_unit("s").asi8 // 86400
    d["minute"] = ((d.end - d.day * 86400) // 60).astype(int)          # minute of the day at the candle's close
    d["ema20"], d["ema50"] = (d.close.ewm(span=n, adjust=False).mean() for n in (20, 50))

    h, _ = signal_bars(bars, "4h")
    side = trail_side(h.close.to_numpy(), true_range(h.high, h.low, h.close).rolling(20).mean().to_numpy())
    ema = h.close.ewm(span=200, adjust=False).mean()
    side = np.where((side == 1) & (h.close > ema), 1, np.where((side == -1) & (h.close < ema), -1, 0))
    side[:200] = 0
    known = (h.index + pd.Timedelta("4h")).as_unit("s").asi8
    at = np.searchsorted(known, d.end.to_numpy(), side="right") - 1
    d["way"] = np.where(at >= 0, side[at], 0)

    x, _ = signal_bars(bars, "1D")
    size = true_range(x.high, x.low, x.close).rolling(20).mean().shift()
    d["D"] = pd.Series(size.to_numpy(), index=x.index.as_unit("s").asi8 // 86400).reindex(d.day).to_numpy()
    return d


def window_of(minute: np.ndarray, include_end: bool) -> np.ndarray:
    """1 or 2 for the window a candle's close belongs to, 0 outside. Market signals count at the end, resting orders at the start."""
    out = np.zeros(len(minute), int)
    for k, (a, b) in enumerate(WINDOWS, 1):
        out[(minute > a) & (minute <= b) if include_end else (minute >= a) & (minute < b)] = k
    return out


def orders(d: pd.DataFrame, entry: str) -> tuple[np.ndarray, np.ndarray, bool]:
    """For each candle's close: side (0 is none), limit price, and whether it is a limit order."""
    c, way, day = d.close, d.way.to_numpy(), d.day
    limit = entry.endswith("_limit")
    win = window_of(d.minute.to_numpy(), not limit)
    level = np.full(len(d), np.nan)
    if entry == "day_break":
        top, bottom = d.high.groupby(day).cummax().groupby(day).shift(), d.low.groupby(day).cummin().groupby(day).shift()
        side = np.where(c > top, 1, np.where(c < bottom, -1, 0))
    elif entry == "open_range":
        side = np.zeros(len(d), int)
        for a, b in WINDOWS:
            first = d[(d.minute > a) & (d.minute <= a + 30)].groupby("day").agg(high=("high", "max"), low=("low", "min"))
            top, bottom = day.map(first.high), day.map(first.low)
            ok = (d.minute > a + 30) & (d.minute <= b)
            side = np.where(ok & (c > top), 1, np.where(ok & (c < bottom), -1, side))
    elif entry == "sweep":
        top, bottom = d.high.rolling(20).max().shift(), d.low.rolling(20).min().shift()
        side = np.where((d.low < bottom) & (c > bottom) & (way == 1), 1, np.where((d.high > top) & (c < top) & (way == -1), -1, 0))
    elif entry == "pullback_limit":
        level = d.ema20.to_numpy()
        side = np.where((d.ema20 > d.ema50) & (c > d.ema20), 1, np.where((d.ema20 < d.ema50) & (c < d.ema20), -1, 0))
    elif entry == "dip_limit":
        side = way.copy()
        for a, b in WINDOWS:
            first = d[(d.minute > a) & (d.minute <= b)].groupby("day").open.first()
            opened = day.map(first).to_numpy()
            # The window's opening price is only known one candle in, except that it equals the close just before it but for a gap
            inside = (d.minute >= a) & (d.minute < b)
            opened = np.where(d.minute == a, c, opened)
            level = np.where(inside, opened - way * DIP * d.D, level)
    elif entry == "random":
        draw = np.random.default_rng(1).random(len(d))
        gap = d.end.diff().median() / 60
        side = np.where(draw < gap / 60, way, 0)                       # about once an hour, the first one counts
    side = np.where((side == way) & (win > 0) & d.D.notna(), side, 0)
    return side, level, limit


def follow(m: dict, d: dict, j: int, last: int, side: int, p: float, R: float, exit_: str, seconds: int, limit: bool):
    """From minute j to at most `last`. p is the bid at entry. Returns exit minute, bid, limit fill, reason."""
    o, h, l, c, t = (m[k] for k in ("open", "high", "low", "close", "t"))
    stop, goal, reason, armed = p - side * R, p + side * R * TARGET / STOP, "stop loss", False
    first = j
    while True:
        end = min(int(np.searchsorted(t, (t[first] // seconds + 1) * seconds)) - 1, last)
        bad = (l if side == 1 else h)[first:end + 1]
        hit = (bad - stop) * side <= 0
        a = int(hit.argmax()) if hit.any() else 10 ** 9
        if exit_ == "plain":
            good = ((h if side == 1 else l)[first:end + 1] - goal) * side >= 0
            if limit and first == j:
                good[0] = False
            b = int(good.argmax()) if good.any() else 10 ** 9
            if b < a:
                return first + b, goal, True, "target"
        if a < 10 ** 9:
            i = first + a
            worse = stop if (limit and i == j) else (min(o[i], stop) if side == 1 else max(o[i], stop))
            return i, worse, False, reason
        if end >= last:
            return last, c[last], False, "end of day"
        if exit_ == "movement":
            k = d["at"].get(int(t[first] // seconds + 1) * seconds)
            if k is not None:
                gain = (d["close"][k] - p) * side
                armed = armed or gain >= 0.5 * R
                if armed and (d["close"][k] - d["ema20"][k]) * side < 0:
                    return end, c[end], False, "movement faded"
                if gain >= R:
                    new = p + side * max(COVER, gain - R)
                    if (new - stop) * side > 0:
                        stop, reason = new, "trailing stop"
        first = end + 1


def simulate(m: dict, d: pd.DataFrame, entry: str, exit_: str, seconds: int, spread: float) -> pd.DataFrame:
    side, level, limit = orders(d, entry)
    t, ends, day, D = m["t"], d.end.to_numpy(), d.day.to_numpy(), d.D.to_numpy()
    win = window_of(d.minute.to_numpy(), not limit)
    known = {"at": {int(e): i for i, e in enumerate(ends)}, "close": d.close.to_numpy(), "ema20": d.ema20.to_numpy()}
    starts, stops = np.searchsorted(t, ends), np.searchsorted(t, ends + seconds)
    used, free, rows = set(), 0, []
    for i in np.flatnonzero(side):
        s, j, key = int(side[i]), int(starts[i]), (day[i], win[i])
        if key in used or j < free or j >= len(t) or t[j] - ends[i] > 300:
            continue
        p = m["open"][j]
        if limit:
            L = level[i]
            bid = L - spread if s == 1 else L                          # the bid at which the order fills
            past = (m["low"] if s == 1 else m["high"])[j:stops[i]]
            hit = (past - (bid - s * PAST)) * s <= 0
            if not hit.any():
                continue
            j += int(hit.argmax())
            p = min(bid, m["open"][j]) if s == 1 else max(bid, m["open"][j])
        last = int(np.searchsorted(t, day[i] * 86400 + FLAT * 60)) - 1
        if last <= j:
            continue
        R = STOP * D[i]
        x, price, at_limit, why = follow(m, known, j, last, s, p, R, exit_, seconds, limit)
        best = max(0.0, ((m["high"][j:x] if s == 1 else m["low"][j:x]) * s).max() - p * s) if x > j else 0.0
        rows.append((m["utc"][j], m["utc"][x], day[i], s, p, price, R, limit, at_limit, best, why))
        used.add(key)
        free = x + 1
    return pd.DataFrame(rows, columns=["entry_time", "exit_time", "day", "side", "entry", "exit", "R", "limit_in", "limit_out", "best", "why"])


def rate(x: pd.DataFrame, cost: str) -> dict:
    spread, slip = COSTS[cost]
    paid = spread + slip * ((~x.limit_in.astype(bool)).astype(int) + (~x.limit_out.astype(bool)).astype(int))
    net = (x.exit - x.entry) * x.side - paid
    full = x.R + spread + 2 * slip
    r = net / full
    equity, top, worst, today, start, done, capped = 1.0, 1.0, 0.0, None, 1.0, False, 0
    for day, ri, best, f, side_paid in zip(x.day, r, x.best, full, paid):
        if day != today:
            today, start, done = day, equity, False
        if done:
            continue
        need = (start * 1.03 / equity - 1) / 0.005                    # result in R that brings the day to +3%
        if need <= (best - side_paid) / f:
            ri, done = need, True
            capped += 1
        equity *= 1 + 0.005 * ri
        done = done or equity <= start * 0.98 or equity >= start * 1.03 - 1e-12
        top = max(top, equity)
        worst = max(worst, 1 - equity / top)
    n = len(x)
    return {"trades": n, "win": round((net > 0).mean() * 100, 1), "pf": round(net[net > 0].div(full).sum() / -net[net < 0].div(full).sum(), 2),
            "t": round(r.mean() / r.std() * n ** 0.5, 2), "return": round((equity - 1) * 100, 1), "max_dd": round(worst * 100, 1),
            "avg_r": round(r.mean(), 3), "capped": capped}


def test(job: tuple[str, str]) -> list[dict]:
    chart, entry = job
    m, d, rows = load_m1(), prepare(load(), CHARTS[chart]), []
    for exit_ in EXITS:
        for cost, (spread, _) in COSTS.items():
            x = simulate(m, d, entry, exit_, CHARTS[chart], spread)
            when = pd.to_datetime(x.entry_time, unit="s")
            for period, (a, b) in PERIODS.items():
                rows.append({"entry": entry, "exit": exit_, "chart": chart, "cost": cost, "period": period, **rate(x[(when >= a) & (when < b)], cost)})
    return rows


def main() -> None:
    load_m1()
    with ProcessPoolExecutor(4) as pool:
        table = pd.DataFrame(sum(pool.map(test, [(c, e) for c in CHARTS for e in ENTRIES]), []))
    if len(sys.argv) > 1:
        table.to_csv(sys.argv[1], index=False)
    key = ["entry", "exit", "chart"]
    pf = table.pivot(index=key, columns=["period", "cost"], values="pf")
    t = table[table.cost == "usual"].pivot(index=key, columns="period", values="t")
    n = table[table.cost == "usual"].pivot(index=key, columns="period", values="trades")
    ok = pd.Series(True, index=pf.index)
    for period, need in (("2009-2018", 3.4), ("2019-2026", 1.7)):
        ok &= (pf[(period, "usual")] >= 1.10) & (pf[(period, "double")] > 1) & (t[period] >= need)
    ok &= n["2009-2018"] >= 300
    pd.set_option("display.width", 250, "display.max_columns", 50, "display.max_rows", 500)
    print(pf.to_string(), "\n", t.join(n, rsuffix=" trades").to_string())
    print("\npassed:", list(ok[ok & (pf.index.get_level_values(0) != "random")].index))
    weaker = pf[[("2009-2018", "usual"), ("2019-2026", "usual")]].min(axis=1).groupby(level=[0, 1]).mean().sort_values(ascending=False)
    print("\nweaker period, average of both charts\n", weaker.round(3).to_string())


if __name__ == "__main__":
    main()
