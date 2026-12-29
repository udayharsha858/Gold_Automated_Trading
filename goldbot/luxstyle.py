"""Test the ideas in docs/luxalgo_test_plan.md. python -m goldbot.luxstyle [results.csv]"""
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from .data import load
from .movement import true_range
from .trend import signal_bars

RISK = 0.005
IDEAS = ("trail_flip", "trail_strong", "trail_retest", "structure", "order_block", "fvg", "reversal_zone", "random")
TIMEFRAMES = {"15m": "15min", "1h": "1h", "4h": "4h"}
PERIODS = {"choose 2009-2018": ("2009-08-01", "2019-01-01"), "check 2019-2026": ("2019-01-01", "2027-01-01"),
           "2026 only": ("2026-01-01", "2027-01-01"), "all": ("2009-08-01", "2027-01-01")}


def trail(c: np.ndarray, atr: np.ndarray, mult: float = 3.0) -> tuple[np.ndarray, np.ndarray]:
    """Trailing stop on closes. Returns its level and direction at each candle's close."""
    level, way = np.full(len(c), np.nan), np.zeros(len(c), int)
    for i in range(len(c)):
        if np.isnan(atr[i]):
            continue
        d = way[i - 1] if i else 0
        if d == 0:
            d, level[i] = 1, c[i] - mult * atr[i]
        elif (c[i] - level[i - 1]) * d < 0:
            d = -d
            level[i] = c[i] - d * mult * atr[i]
        else:
            new = c[i] - d * mult * atr[i]
            level[i] = max(level[i - 1], new) if d == 1 else min(level[i - 1], new)
        way[i] = d
    return level, way


def breaks(h: np.ndarray, l: np.ndarray, c: np.ndarray, n: int) -> tuple[np.ndarray, np.ndarray]:
    """Closes through the last swing point, each used once. A swing point needs n lower (higher) candles on both sides,
    so it is known only n candles later. Returns the break (+1, -1, 0) and where the broken swing point was."""
    side, origin = np.zeros(len(c), int), np.zeros(len(c), int)
    top = bottom = -1
    for i in range(2 * n, len(c)):
        k = i - n
        if h[k] >= h[k - n:i + 1].max():
            top = k
        if l[k] <= l[k - n:i + 1].min():
            bottom = k
        if top >= 0 and c[i] > h[top]:
            side[i], origin[i], top = 1, top, -1
        elif bottom >= 0 and c[i] < l[bottom]:
            side[i], origin[i], bottom = -1, bottom, -1
    return side, origin


def last(x: np.ndarray) -> np.ndarray:
    return pd.Series(x).replace(0, np.nan).ffill().fillna(0).to_numpy(int)


def order_blocks(h, l, c, atr, side, origin, trend) -> tuple[np.ndarray, np.ndarray]:
    out, stop = np.zeros(len(c), int), np.full(len(c), np.nan)
    zone = {1: None, -1: None}
    for i in range(len(c)):
        for s in (1, -1):
            if zone[s]:
                lo, hi = zone[s]
                if s == 1 and l[i] <= hi or s == -1 and h[i] >= lo:       # first return uses the block up
                    if (c[i] - (lo if s == 1 else hi)) * s > 0 and trend[i] == s:
                        out[i], stop[i] = s, (lo - atr[i] / 4) if s == 1 else (hi + atr[i] / 4)
                    zone[s] = None
        if side[i]:
            s, part = side[i], slice(origin[i], i)
            k = origin[i] + int(l[part].argmin() if s == 1 else h[part].argmax())
            zone[s] = (l[k], h[k])
    return out, stop


def gaps(h, l, c, atr, trend, wait: int = 50) -> tuple[np.ndarray, np.ndarray]:
    out, stop = np.zeros(len(c), int), np.full(len(c), np.nan)
    zone = {1: None, -1: None}
    for i in range(2, len(c)):
        for s in (1, -1):
            if zone[s]:
                lo, hi, made = zone[s]
                if i - made > wait:
                    zone[s] = None
                elif s == 1 and l[i] <= hi or s == -1 and h[i] >= lo:
                    if (c[i] - (lo if s == 1 else hi)) * s > 0 and trend[i] == s:
                        out[i], stop[i] = s, (lo - atr[i] / 4) if s == 1 else (hi + atr[i] / 4)
                    zone[s] = None
        if l[i] - h[i - 2] >= atr[i] / 2:
            zone[1] = (h[i - 2], l[i], i)
        if l[i - 2] - h[i] >= atr[i] / 2:
            zone[-1] = (h[i], l[i - 2], i)
    return out, stop


def signals(d: pd.DataFrame, idea: str) -> dict:
    """Per candle, known at its close: side, stop price, reward multiple, moving target, and the side to close on."""
    o, h, l, c = (d[k].to_numpy() for k in ("open", "high", "low", "close"))
    a = true_range(d.high, d.low, d.close).rolling(20).mean().to_numpy()
    trend = np.sign(c - d.close.ewm(span=200, adjust=False).mean().to_numpy()).astype(int)
    mean = d.close.rolling(50).mean().to_numpy()
    nan = np.full(len(d), np.nan)
    level, way = trail(c, a)
    flip = np.where(way != np.r_[0, way[:-1]], way, 0)
    side, stop, reward, target, leave = np.zeros(len(d), int), nan, np.nan, None, np.zeros(len(d), int)
    if idea in ("trail_flip", "trail_strong", "trail_retest", "random"):
        leave = way                                                      # close any trade against the trail
        if idea == "trail_flip":
            side = flip
        elif idea == "trail_strong":
            side = np.where(flip == trend, flip, 0)
        elif idea == "random":
            side = np.where((np.random.default_rng(1).random(len(d)) < 0.05) & (trend == way), trend, 0)
        else:
            near = np.where(way == 1, l <= level + a, h >= level - a)
            side = np.where(near & ((c - o) * way > 0) & (flip == 0), way, 0)
            target = (mean + 3 * a, mean - 3 * a)
    elif idea in ("structure", "order_block"):
        small, origin = breaks(h, l, c, 5)
        if idea == "structure":
            big = last(breaks(h, l, c, 50)[0])
            side, leave = np.where(small == big, small, 0), small
        else:
            side, stop = order_blocks(h, l, c, a, small, origin, trend)
            reward = 2.0
    elif idea == "fvg":
        side, stop = gaps(h, l, c, a, trend)
        reward = 2.0
    elif idea == "reversal_zone":
        low, high = c < mean - 3 * a, c > mean + 3 * a
        side = np.where(np.r_[False, low[:-1]] & ~low, 1, np.where(np.r_[False, high[:-1]] & ~high, -1, 0))
        stop, target = c - side * 2 * a, (mean, mean)
    else:
        raise ValueError(idea)
    side = np.where(np.isnan(a) | (np.arange(len(d)) < 200), 0, side)
    return {"side": side, "stop": np.where(np.isnan(stop), c - side * 4 * a, stop), "reward": reward, "target": target, "leave": leave}


def simulate(bars: pd.DataFrame, d: pd.DataFrame, start: pd.Series, g: dict) -> pd.DataFrame:
    o, h, l = (bars[k].to_numpy() for k in ("open", "high", "low"))
    first = np.append(np.searchsorted(start.to_numpy(), d.index.to_numpy()), len(bars))
    day = d.index.normalize().as_unit("s").asi8 // 86400
    rows, i, n = [], 0, len(d)
    picks = np.flatnonzero(g["side"])
    while True:
        at = np.searchsorted(picks, i)
        if at == len(picks) or picks[at] + 1 >= n:
            break
        i = picks[at]
        s, stop, j = g["side"][i], g["stop"][i], first[i + 1]
        entry = o[j]
        risk = (entry - stop) * s
        if risk <= 0:
            i += 1
            continue
        goal = entry + s * g["reward"] * risk
        k, exit_, limit, flipped = i + 1, None, False, False
        while exit_ is None and k < n:
            if g["target"]:
                goal = g["target"][0 if s == 1 else 1][k - 1]
            if k > i + 1 and g["leave"][k - 1] == -s:
                exit_, x, flipped = o[first[k]], first[k], True
                break
            a, b = first[k], first[k + 1]
            bad = np.flatnonzero((l[a:b] <= stop) if s == 1 else (h[a:b] >= stop))
            good = np.flatnonzero((h[a:b] >= goal) if s == 1 else (l[a:b] <= goal))
            if len(bad) and (not len(good) or bad[0] <= good[0]):
                x = a + bad[0]
                exit_ = min(o[x], stop) if s == 1 else max(o[x], stop)
            elif len(good):
                x = a + good[0]
                exit_, limit = (max(o[x], goal) if s == 1 else min(o[x], goal)), True
            else:
                k += 1
        if exit_ is None:
            break
        rows.append((bars.index[j], bars.index[x], s, entry, exit_, risk, limit, day[k] - day[i + 1]))
        i = k - 1 if flipped else k     # a flip closes and can reverse at the same open
    return pd.DataFrame(rows, columns=["entry_time", "exit_time", "side", "entry", "exit", "risk", "limit_fill", "nights"])


def score(x: pd.DataFrame, factor: float) -> dict:
    cost = factor * (0.30 + 0.10 * np.where(x.limit_fill, 1, 2) + x.nights * np.where(x.side == 1, 0.06, 0.01) / 365 * x.entry)
    r = ((x.exit - x.entry) * x.side - cost) / (x.risk + factor * 0.50)
    equity = np.r_[1.0, np.cumprod(1 + RISK * r)]
    return {"pf": r[r > 0].sum() / -r[r < 0].sum(), "t": r.mean() / r.std() * len(r) ** 0.5, "win%": (r > 0).mean() * 100,
            "avg_r": r.mean(), "return": (equity[-1] - 1) * 100, "max_dd": (1 - equity / np.maximum.accumulate(equity)).max() * 100}


def test(job: tuple[str, str]) -> list[dict]:
    name, idea = job
    bars = load()
    d, start = signal_bars(bars, TIMEFRAMES[name])
    trades, rows = simulate(bars, d, start, signals(d, idea)), []
    for period, (a, b) in PERIODS.items():
        x = trades[(trades.entry_time >= pd.Timestamp(a, tz="UTC")) & (trades.entry_time < pd.Timestamp(b, tz="UTC"))]
        free, normal, double = (score(x, f) for f in (0, 1, 2))
        need = 3.3 if period.startswith("choose") else 1.7
        rows.append({"period": period, "idea": idea, "tf": name, "trades": len(x), "win%": normal["win%"], "pf_free": free["pf"],
                     "pf": normal["pf"], "pf_double": double["pf"], "avg_r": normal["avg_r"], "t": normal["t"], "return": normal["return"],
                     "max_dd": normal["max_dd"],
                     "passes": period[:3] in ("cho", "che") and normal["pf"] >= 1.10 and double["pf"] > 1 and normal["t"] >= need and len(x) >= 100})
    return rows


def main() -> None:
    with ProcessPoolExecutor(4) as pool:
        table = pd.DataFrame(sum(pool.map(test, [(n, e) for n in TIMEFRAMES for e in IDEAS]), [])).round(2)
    pd.set_option("display.width", 250)
    for period, x in table.groupby("period", sort=False):
        print(f"\n{period}\n{x.drop(columns='period').to_string(index=False)}")
    if len(sys.argv) > 1:
        table.to_csv(sys.argv[1], index=False)


if __name__ == "__main__":
    main()
