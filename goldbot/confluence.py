"""Test the rules in docs/confluence_test_plan.md. python -m goldbot.confluence [results.csv]

Prices are bids. Times are server time (New York plus 7 hours). A buy and a sell side are the same rule mirrored.
"""
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from .data import load
from .movement import true_range
from .points import load_m1
from .scalp_v2 import CHARTS, PERIODS, trail_side, window_of
from .trend import signal_bars

PARTS = ("contrarian", "divergence", "choch", "catcher", "eq_sweep")
LATER = ("order_block", "smart_trail", "strong_break")                            # added to the plan last, not tested with the "lux" exit
ENTRIES = PARTS + ("day_break", "combo", "random") + LATER
EXITS = ("target", "lux")
WIDE = ("day_break", "combo", "random") + LATER                                          # entries also tested with the "wide" exit
COSTS = {"free": (0.0, 0.0), "just": (0.10, 0.10), "bright": (0.28, 0.10), "double": (0.56, 0.20)}     # spread with commission, slippage per market or stop fill
OPEN, SHUT, FLAT = 10 * 60, 19 * 60, 23 * 60 + 30
REWARD, COVER, PER_DAY, HOLD, RISK = 1.5, 0.50, 4, 60, 0.0025
BAR = 60                                                                           # a close is known this many seconds after the minute starts
NEAR, FAR = 0.10, 0.25                                                             # stop limits, parts of the average daily range


def wilder(x: pd.Series, n: int) -> pd.Series:
    return x.ewm(alpha=1 / n, adjust=False, min_periods=n).mean()


def adx(d: pd.DataFrame, n: int = 14) -> np.ndarray:
    up, down = d.high.diff(), -d.low.diff()
    tr = wilder(true_range(d.high, d.low, d.close), n)
    plus = 100 * wilder(up.where((up > down) & (up > 0), 0.0), n) / tr
    minus = 100 * wilder(down.where((down > up) & (down > 0), 0.0), n) / tr
    return wilder(100 * (plus - minus).abs() / (plus + minus), n).to_numpy()


def rsi(c: pd.Series, n: int = 14) -> np.ndarray:
    move = c.diff()
    gain, loss = wilder(move.clip(lower=0), n), wilder(-move.clip(upper=0), n)
    return (100 - 100 / (1 + gain / loss)).to_numpy()


def pivots(low: np.ndarray, n: int) -> np.ndarray:
    """True where the candle n back is the lowest of the 2n+1 around it, so it is known now."""
    out = np.zeros(len(low), bool)
    w = np.lib.stride_tricks.sliding_window_view(low, 2 * n + 1)
    out[2 * n:] = w[:, n] <= w.min(axis=1)
    return out


def divergence(low: np.ndarray, r: np.ndarray, n: int = 5) -> np.ndarray:
    """Pivot lows of the RSI: price lower than at the last one, RSI higher."""
    out, before = np.zeros(len(low), bool), None
    for i in np.flatnonzero(pivots(np.where(np.isnan(r), np.inf, r), n)):
        k = i - n
        if not np.isfinite(r[k]):
            continue
        if before is not None and 5 <= k - before <= 60 and low[k] < low[before] and r[k] > r[before]:
            out[i] = True
        before = k
    return out


def structure(h: np.ndarray, l: np.ndarray, c: np.ndarray, n: int = 8) -> np.ndarray:
    """+1 or -1 where a close breaks the last swing against the direction of the break before it."""
    tops, bottoms = pivots(-h, n), pivots(l, n)
    out, top, bottom, way = np.zeros(len(c), int), np.inf, -np.inf, 0
    for i in range(len(c)):
        if tops[i]:
            top = h[i - n]
        if bottoms[i]:
            bottom = l[i - n]
        s = 1 if c[i] > top else -1 if c[i] < bottom else 0
        if s:
            out[i] = s if way == -s else 0
            way = s
            top, bottom = (np.inf, bottom) if s == 1 else (top, -np.inf)
    return out


def equal_sweep(l: np.ndarray, c: np.ndarray, atr: np.ndarray, n: int = 3) -> np.ndarray:
    found, out, before, level = pivots(l, n), np.zeros(len(l), bool), np.nan, np.nan
    for i in range(len(l)):
        if l[i] < level:                                   # each pair is used once
            out[i] = c[i] > level
            level = np.nan
        if found[i]:
            now = l[i - n]
            if abs(now - before) <= 0.1 * atr[i] and l[i - n + 1:i + 1].min() >= min(now, before):
                level = min(now, before)
            before = now
    return out


def order_block(h: np.ndarray, l: np.ndarray, c: np.ndarray, n: int = 5) -> np.ndarray:
    """Buy side. First return to the lowest candle of the move that broke the last swing high, closing above its low."""
    tops, out, top, at, block = pivots(-h, n), np.zeros(len(c), bool), np.inf, 0, None
    for i in range(len(c)):
        if block and l[i] <= block[1]:
            out[i] = c[i] > block[0]
            block = None
        if tops[i]:
            top, at = h[i - n], i - n
        if c[i] > top:
            k = at + int(l[at:i].argmin())
            block, top = (l[k], h[k]), np.inf
    return out


def confirmed(bars: pd.DataFrame, ends: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Direction that 30m and 1h agree on, and whether both have ADX at 22 or more, from their last finished candles."""
    sides, strong = [], np.ones(len(ends), bool)
    for name in ("30min", "1h"):
        x, _ = signal_bars(bars, name)
        way = trail_side(x.close.to_numpy(), true_range(x.high, x.low, x.close).rolling(20).mean().to_numpy())
        above = np.sign((x.close - x.close.ewm(span=50, adjust=False).mean()).to_numpy()).astype(int)
        side = np.where(way == above, way, 0)
        side[:100] = 0
        at = np.searchsorted((x.index + pd.Timedelta(name)).as_unit("s").asi8, ends, side="right") - 1
        sides.append(np.where(at >= 0, side[at], 0))
        strong &= (at >= 0) & (adx(x)[at] >= 22)
    return np.where(sides[0] == sides[1], sides[0], 0), strong


def prepare(bars: pd.DataFrame, seconds: int) -> pd.DataFrame:
    d, _ = signal_bars(bars, f"{seconds // 60}min")
    d["end"] = (d.index + pd.Timedelta(seconds=seconds)).as_unit("s").asi8
    d["day"] = d.index.as_unit("s").asi8 // 86400
    d["minute"] = ((d.end - d.day * 86400) // 60).astype(int)
    d["way"], strong = confirmed(bars, d.end.to_numpy())
    x, _ = signal_bars(bars, "1D")
    size = true_range(x.high, x.low, x.close).rolling(20).mean().shift()
    d["D"] = pd.Series(size.to_numpy(), index=x.index.as_unit("s").asi8 // 86400).reindex(d.day).to_numpy()

    h, l, c = (d[k].to_numpy() for k in ("high", "low", "close"))
    a = true_range(d.high, d.low, d.close).rolling(14).mean().to_numpy()
    mean = d.close.ewm(span=50, adjust=False).mean().to_numpy()
    d["trail"] = trail_side(c, a, 2.0)
    d["zone"] = np.where(c > mean + 2.5 * a, 1, np.where(c < mean - 2.5 * a, -1, 0))
    zone, trail, r = d.zone.to_numpy(), d.trail.to_numpy(), rsi(d.close)
    before = lambda v: np.r_[0, v[:-1]]
    d["contrarian"] = np.where((before(zone) == -1) & (zone != -1), 1, np.where((before(zone) == 1) & (zone != 1), -1, 0))
    d["divergence"] = divergence(l, r).astype(int) - divergence(-h, -r).astype(int)
    d["choch"] = structure(h, l, c)
    d["catcher"] = np.where((trail != before(trail)) & (adx(d) >= 22), trail, 0)
    d["eq_sweep"] = equal_sweep(l, c, a).astype(int) - equal_sweep(-h, -c, a).astype(int)
    top, bottom = d.high.groupby(d.day).cummax().groupby(d.day).shift(), d.low.groupby(d.day).cummin().groupby(d.day).shift()
    d["day_break"] = np.where(c > top, 1, np.where(c < bottom, -1, 0))
    d["strong_break"] = np.where(strong, d.day_break, 0)
    big = trail_side(c, a, 3.0)
    d["smart_trail"] = np.where(big != before(big), big, 0)
    d["order_block"] = order_block(h, l, c).astype(int) - order_block(-l, -h, -c).astype(int)
    d["combo"] = 0
    for s in (1, -1):
        votes = sum((d[k] == s).rolling(6, min_periods=1).max() for k in PARTS)
        fresh = (d[list(PARTS)] == s).any(axis=1)
        d.loc[(votes >= 2) & (votes.shift() < 2) & fresh, "combo"] = s
    d["random"] = np.where(np.random.default_rng(1).random(len(d)) < seconds / 3600, d.way, 0)
    d["below"] = c - d.low.rolling(10).min().to_numpy() + a / 4       # stop distance for a buy, before its limits
    d["above"] = d.high.rolling(10).max().to_numpy() - c + a / 4
    return d


def simulate(m: dict, d: pd.DataFrame, entry: str, exit_: str, seconds: int) -> pd.DataFrame:
    t, o, h, l, c = (m[k] for k in ("t", "open", "high", "low", "close"))
    ends, day, D, minute, close = (d[k].to_numpy() for k in ("end", "day", "D", "minute", "close"))
    side = np.where((d[entry] == d.way) & (minute >= OPEN) & (minute <= SHUT) & ~np.isnan(D), d[entry], 0)
    width = np.clip(np.where(side == 1, d.below, d.above), NEAR * D, FAR * D)
    window, used, reward = window_of(minute, True), set(), REWARD
    if exit_ == "wide":
        side, width, reward = np.where(window > 0, side, 0), FAR * D, 2.0
    trail, zone = d.trail.to_numpy(), d.zone.to_numpy()
    starts = np.searchsorted(t, ends)
    free, today, count, rows = 0, None, 0, []
    for i in np.flatnonzero(side):
        j, s = int(starts[i]), int(side[i])
        if j < free or j >= len(t) or t[j] - ends[i] > 300:
            continue
        if day[i] != today:
            today, count = day[i], 0
        if count >= PER_DAY or exit_ == "wide" and (day[i], window[i]) in used:
            continue
        last = int(np.searchsorted(t, day[i] * 86400 + FLAT * 60)) - 1
        if last <= j:
            continue
        p, R = o[j], float(width[i])
        stop, goal, why = p - s * R, p + s * reward * R, "stop loss"
        x = None
        k, first = i + 1, j                                  # candle k is the one that minute `first` belongs to
        while x is None:
            end = min(int(starts[k]) - 1, last) if k < len(ends) else last
            if end >= first:
                hit = ((l if s == 1 else h)[first:end + 1] - stop) * s <= 0
                a = int(hit.argmax()) if hit.any() else 10 ** 9
                if exit_ != "lux":
                    good = ((h if s == 1 else l)[first:end + 1] - goal) * s >= 0
                    good &= t[first:end + 1] >= t[j] + HOLD
                    b = int(good.argmax()) if good.any() else 10 ** 9
                    if b < a:
                        x, price, at_limit, why = first + b, goal, True, "target"
                        break
                if a < 10 ** 9:
                    x, at_limit = first + a, False
                    price = min(o[x], stop) if s == 1 else max(o[x], stop)
                    break
            if end >= last or k >= len(ends):
                x, price, at_limit, why = last, c[last], False, "end of day"
                break
            if exit_ == "lux" and end >= first:
                turned = trail[k] == -s and trail[k - 1] == s
                if turned or zone[k] == s:
                    x, price, at_limit, why = end, c[end], False, "trend turned" if turned else "far zone reached"
                    break
                if (close[k] - p) * s >= R and (p + s * COVER - stop) * s > 0:
                    stop, why = p + s * COVER, "moved stop"
            first, k = max(end + 1, first), k + 1
        best = max(0.0, (((h if s == 1 else l)[j:x] - p) * s).max()) if x > j else 0.0
        rows.append((m["utc"][j], m["utc"][x], day[i], s, p, price, R, at_limit, best, why, int(t[x] - t[j]) + (0 if at_limit or "stop" in why else BAR)))
        count += 1
        used.add((day[i], window[i]))
        free = x + 1
    return pd.DataFrame(rows, columns=["entry_time", "exit_time", "day", "side", "entry", "exit", "R", "limit_out", "best", "why", "held"])


def results(x: pd.DataFrame, cost: str) -> tuple[np.ndarray, np.ndarray]:
    """Result of each trade in units of its full planned loss, and what that loss is in dollars an ounce."""
    spread, slip = COSTS[cost]
    full = (x.R + spread + 2 * slip).to_numpy()
    paid = spread + slip * (1 + (~x.limit_out.astype(bool)).astype(int))
    return (((x.exit - x.entry) * x.side - paid) / full).to_numpy(), full


def rate(x: pd.DataFrame, cost: str) -> dict:
    r, full = results(x, cost)
    equity, top, worst, today, start, done = 1.0, 1.0, 0.0, None, 1.0, False
    for day, ri, best, f in zip(x.day, r, x.best, full):
        if day != today:
            today, start, done = day, equity, False
        if done:
            continue
        need = (start * 1.03 / equity - 1) / RISK
        if need <= (best - COSTS[cost][0] - COSTS[cost][1]) / f:
            ri = need
        equity *= 1 + RISK * ri
        done = equity <= start * 0.97 or equity >= start * 1.03 - 1e-12
        top = max(top, equity)
        worst = max(worst, 1 - equity / top)
    n = len(x)
    if n < 10:
        return {"trades": n}
    return {"trades": n, "win": round((r > 0).mean() * 100, 1), "pf": round(r[r > 0].sum() / -r[r < 0].sum(), 3), "avg_r": round(r.mean(), 3),
            "t": round(r.mean() / r.std() * n ** 0.5, 2), "return": round((equity - 1) * 100, 1), "max_dd": round(worst * 100, 1),
            "under_60s": round((x.held < HOLD).mean() * 100, 1), "minutes": round(x.held.median() / 60)}


def test(chart: str) -> list[dict]:
    m, d, rows = load_m1(), prepare(load(), CHARTS[chart]), []
    for entry in ENTRIES:
        for exit_ in (("target",) if entry in LATER else EXITS) + (("wide",) if entry in WIDE else ()):
            x = simulate(m, d, entry, exit_, CHARTS[chart])
            when = pd.to_datetime(x.entry_time, unit="s")
            for cost in COSTS:
                for period, (a, b) in PERIODS.items():
                    rows.append({"entry": entry, "exit": exit_, "chart": chart, "cost": cost, "period": period, **rate(x[(when >= a) & (when < b)], cost)})
    return rows


def main() -> None:
    load_m1()
    with ProcessPoolExecutor(2) as pool:
        table = pd.DataFrame(sum(pool.map(test, CHARTS), []))
    if len(sys.argv) > 1:
        table.to_csv(sys.argv[1], index=False)
    key = ["entry", "exit", "chart"]
    pf = table.pivot(index=key, columns=["period", "cost"], values="pf")
    main_ = table[table.cost == "bright"]
    t, n = (main_.pivot(index=key, columns="period", values=k) for k in ("t", "trades"))
    ok = n["2009-2018"] >= 300
    for period, need in (("2009-2018", 3.4), ("2019-2026", 1.7)):
        ok &= (pf[(period, "bright")] >= 1.10) & (pf[(period, "double")] > 1) & (t[period] >= need)
    pd.set_option("display.width", 250, "display.max_columns", 50, "display.max_rows", 500)
    for period, x in main_.groupby("period", sort=False):
        print(f"\n{period}\n{x.drop(columns=['period', 'cost']).to_string(index=False)}")
    print("\npassed:", list(ok[ok & (pf.index.get_level_values(0) != "random")].index))
    weaker = pf[[("2009-2018", "bright"), ("2019-2026", "bright")]].min(axis=1).groupby(level=[0, 1]).mean().sort_values(ascending=False)
    print("\nweaker period, average of both charts\n", weaker.round(3).to_string())


if __name__ == "__main__":
    main()
