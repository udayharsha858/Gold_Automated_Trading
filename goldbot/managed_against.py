"""Test the rules in docs/managed_against_test_plan.md. python -m goldbot.managed_against [versions]"""
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from . import fast_challenge, levels_filter as sl1, luxlayout as lux
from .confluence import COSTS, COVER, HOLD, adx, confirmed, results
from .data import load
from .levels import NONE, STOP, first, setups
from .no_against import without
from .one_trade import together
from .partial_exit import EVEN, SPANS, longest
from .points import load_m1
from .spread_stop import cheap
from .trend import signal_bars

VERSIONS = ("v1.30", "v1.40", "cut", "half", "full rule", "1:1 only", "movement only", "half risk", "from start", "from start, half")
HOUR, YEAR = 4, 252                                                                   # candles; trading days
fast_challenge.QUARTER = YEAR


def trend_power(bars: pd.DataFrame, ends: np.ndarray) -> np.ndarray:
    """Average ADX of the last finished 30m and 1h candles."""
    out = np.zeros(len(ends))
    for name in ("30min", "1h"):
        x, _ = signal_bars(bars, name)
        at = np.searchsorted((x.index + pd.Timedelta(name)).as_unit("s").asi8, ends, side="right") - 1
        out += np.where(at >= 0, adx(x)[at], np.nan) / 2
    return out


class Manager:
    """Changes the exit of SL1 trades against the trend. Remembers the result and what was closed on the way."""

    def __init__(self, m: dict, d: pd.DataFrame, strong: np.ndarray, version: str, power: np.ndarray | None = None):
        self.m, self.version, self.done, self.power = m, version, {}, power
        self.rsi = d.rsi.to_numpy()
        self.close, self.end, self.way, self.atr = (d[k].to_numpy() for k in ("close", "end", "way", "atr"))
        self.strong, self.after = strong, np.searchsorted(m["t"], d.end.to_numpy())

    def r(self, row: tuple, price: float, limit: bool) -> float:
        spread, slip = COSTS["bright"]
        return ((price - row[4]) * row[3] - spread - slip * (1 + (not limit))) / (row[6] + spread + 2 * slip)

    def cut(self, s: int, ke: int, x: int) -> int | None:
        """First candle after which the trade is cut, if that is before minute x."""
        if self.version.startswith("from start"):
            k = np.arange(ke + 2, np.searchsorted(self.after, x + 1))                 # ke + 1 is the candle of the entry: the start
            k = k[self.after[k] - 1 < x]
            both = ((self.rsi[k] - self.rsi[ke + 1]) * s < 0) & (self.way[k] == -s) & (self.power[k] >= self.power[ke + 1]) if len(k) else np.zeros(0, bool)
            return int(k[both.argmax()]) if both.any() else None
        k = np.arange(ke + 1 + HOUR, np.searchsorted(self.after, x + 1))              # the hour starts after the entry
        k = k[self.after[k] - 1 < x]
        weak = (self.close[k] - self.close[k - HOUR]) * s < 0
        if self.version != "movement only":
            weak &= (self.way[k] == -s) & self.strong[k]
        return int(k[weak.argmax()]) if weak.any() else None

    def __call__(self, row: tuple, last: int) -> tuple:
        m, version = self.m, self.version
        t, s, p, R, i = m["t"], row[3], row[4], row[6], row[11]
        at, x = (int(np.searchsorted(m["utc"], v)) for v in row[:2])
        price, limit, part, weight = row[5], row[7], None, 1.0
        ke = int(np.searchsorted(self.end, t[at], side="right")) - 1
        against = self.way[ke] == -s
        good, bad = (m["high"], m["low"]) if s == 1 else (m["low"], m["high"])
        if against and version == "half risk":
            weight = 0.5
        elif against and version not in ("v1.30", "v1.40"):
            k = self.cut(s, ke, x) if version != "1:1 only" else None
            e = int(self.after[k]) - 1 if k is not None else NONE
            goal = p + s * R
            begin = max(at + 1, int(np.searchsorted(t, t[at] + HOLD)))
            g = first((good[begin:x + 1] - goal) * s >= 0) + begin if version in ("1:1 only", "full rule") else NONE
            if g < min(e, NONE) and (g < x or row[9] == "TP2"):                       # a stop in the same minute comes first
                n = int(np.searchsorted(self.end, t[g], side="right")) - 1            # last finished candle
                base = self.close[n - HOUR] if n - HOUR > ke else p
                holds = version == "full rule" and (self.close[n] - base) * s >= self.atr[n] and not (self.way[n] == -s and self.strong[n])
                if not holds:
                    x, price, limit, e = g, goal, True, NONE
            if e < NONE and "half" not in version:
                x, price, limit = e, m["close"][e], False
            elif e < NONE:
                part, even = (e, self.r(row, m["close"][e], False)), p + s * COVER
                if (m["close"][e] - even) * s > 0:
                    b = first((bad[e + 1:x + 1] - even) * s <= 0) + e + 1
                    if b <= x:
                        x, price, limit = b, (min if s == 1 else max)(m["open"][b], even), False
                else:
                    b = first((good[e + 1:x + 1] - even) * s >= 0) + e + 1
                    if b < x:                                                         # a stop in the same minute comes first
                        x, price, limit = b, even, True
        r = self.r(row, price, limit)
        r = weight * r if part is None else (part[1] + r) / 2
        self.done[row[0]] = (r, m["utc"][part[0]] if part else 0, part[1] if part else 0.0, weight, bool(against))
        return x + 1, (row[0], m["utc"][x], *row[2:5], price, R, limit, *row[8:10], int(t[x] - t[at]), i)

    def add(self, x: pd.DataFrame) -> pd.DataFrame:
        extra = pd.DataFrame([self.done[v] for v in x.entry_time], columns=["r", "part_time", "part_r", "weight", "against"], index=x.index)
        return pd.concat([x, extra], axis=1)


def alone(m: dict, d: pd.DataFrame, manage: Manager) -> pd.DataFrame:
    a, free, rows = sl1.arrays(d), 0, []
    for i, s, j, last in setups(m, d, "lux", True):
        if j >= free:
            free, row = sl1.one(m, a, i, s, j, last, "di", "tp2")
            if row:
                free, row = manage(row, last)
                rows.append(row)
    return pd.DataFrame(rows, columns=sl1.COLUMNS)


def path(bars: pd.DataFrame, x: pd.DataFrame) -> tuple[list, np.ndarray]:
    """As fast_challenge.prepare, for given trades, with a part closed on the way and a smaller size."""
    t = bars.index.as_unit("s").asi8
    clock = bars.index.tz_convert("America/New_York").tz_localize(None) + pd.Timedelta(hours=6)
    day = clock.as_unit("s").asi8 // 86400
    calendar = np.unique(day[bars.index >= "2009-08-01"])
    lo, hi, cl = (bars[k].to_numpy() for k in ("low", "high", "close"))
    rows = []
    for k, y in enumerate(x[x.entry_time >= pd.Timestamp("2009-08-01").timestamp()].itertuples()):
        i, j = (int(np.searchsorted(t, v, side="right")) - 1 for v in (y.entry_time, y.exit_time))
        full, s = y.R + fast_challenge.FEES, y.side
        a, b = (lo, hi) if s == 1 else (hi, lo)
        worst, best, close = (y.weight * ((v[i:j + 1] - y.entry) * s - fast_challenge.FEES) / full for v in (a, b, cl))
        if y.part_time:
            q = int(np.searchsorted(t, y.part_time, side="right")) - 1 - i + 1
            for v in (worst, best, close):
                v[q:] = (v[q:] + y.part_r) / 2
        worst[0], best[0] = np.clip(worst[0], -y.weight, 0), min(best[0], close[0])
        worst[-1], best[-1], close[-1] = min(y.r, worst[-2] if j > i else 0), y.r, y.r
        for n in range(j - i + 1):
            rows.append((i + n, k, int(np.searchsorted(calendar, day[i + n])), float(worst[n]), float(best[n]), float(close[n]), n == 0, n == j - i))
    rows.sort()
    return rows, calendar


def challenge(rows: list, calendar: np.ndarray, risk: float = 0.005) -> list:
    day, out = np.array([r[2] for r in rows]), []
    for i in range(0, len(calendar) - YEAR, 21):
        a, b = np.searchsorted(day, (i, i + YEAR))
        new = next((r[1] for r in rows[a:] if r[6]), 10 ** 9)
        mine = [r for r in rows[a:b] if r[1] >= new]
        for bot in (False, True):
            out.append((pd.Timestamp(calendar[i] * 86400, unit="s"), "bot" if bot else "firm", fast_challenge.account(mine, i, risk, bot)[0]))
    return out


def summary(x: pd.DataFrame, risk: float = 0.5) -> dict:
    r = x.sort_values("exit_time").r
    total, month = r.cumsum() * risk, (x.r * risk).groupby(pd.to_datetime(x.exit_time, unit="s").dt.to_period("M")).sum()
    fall = (np.maximum(total.cummax(), 0) - total).max()
    return {"trades": len(r), "fall_%": round(fall, 1), "losses in a row": longest(r < -EVEN), "no real win in a row": longest(r <= EVEN), "avg loss_R": round(r[r < -EVEN].mean(), 2),
            "worst month_%": round(month.min(), 1), "win_%": round((r > EVEN).mean() * 100), "avg win_R": round(r[r > EVEN].mean(), 2), "PF": round(r[r > 0].sum() / -r[r <= 0].sum(), 2),
            "total_%": round(r.sum() * risk, 1), "total/fall": round(r.sum() * risk / fall, 2)}


def run(version: str) -> tuple[list, list, list]:
    m, bars = load_m1(), load()
    d5, d15 = lux.features(bars, 300), sl1.lines(lux.features(bars, 900), level=25)
    strong = confirmed(bars, d15.end.to_numpy())[1]
    d5, d15 = cheap(d5, "dip", d5.R), cheap(d15, "lux", (STOP - 1) * d15.R)
    d = without(d15, "while it waits") if version == "v1.40" else d15
    power = trend_power(bars, d15.end.to_numpy())
    one, two = Manager(m, d, strong, version, power), Manager(m, d, strong, version, power)
    single = one.add(alone(m, d, one))
    trend, touch = together(m, d5, d, manage=two)
    trend = trend.assign(r=results(trend, "bright")[0], part_time=0, part_r=0.0, weight=1.0, against=False)
    both = pd.concat([trend, two.add(touch)]).sort_values("entry_time").reset_index(drop=True)
    if version == "v1.30":
        assert single[sl1.COLUMNS].equals(sl1.simulate(m, d, "di", "tp2")) and np.allclose(single.r, results(single, "bright")[0])
    rows, groups, accounts = [], [], []
    for bots, x in (("SL1 alone", single), ("both bots", both)):
        when = pd.to_datetime(x.entry_time, unit="s")
        for span, (a, b) in SPANS.items():
            part = x[(when >= a) & (when < b)]
            rows.append({"bots": bots, "span": span, "version": version, **summary(part)})
            if bots == "SL1 alone" and part.against.sum() > 5:
                groups.append({"span": span, "version": version, **summary(part[part.against])})
        accounts += [{"bots": bots, "version": version, "start": s, "limits": n, "end": e} for s, n, e in challenge(*path(bars, x))]
    return rows, groups, accounts


def main() -> None:
    load_m1()
    with ProcessPoolExecutor(4) as pool:
        rows, groups, accounts = (pd.DataFrame(sum(v, [])) for v in zip(*pool.map(run, sys.argv[1:] or VERSIONS)))
    pd.set_option("display.width", 260, "display.max_columns", 40, "display.max_rows", 500)
    print(rows.sort_values(["bots", "span"], kind="stable").to_string(index=False))
    print("\nTRADES AGAINST THE TREND, SL1 alone\n", groups.sort_values("span", kind="stable").to_string(index=False))
    for name, a, b in (("all", "2009", "2027"), ("2009-2021", "2009", "2022"), ("2022-2026", "2022", "2027")):
        y = accounts[(accounts.start >= a) & (accounts.start < b)]
        t = y.groupby(["bots", "limits", "version", "end"], sort=False).size().unstack(fill_value=0)
        print("\nACCOUNTS started", name, "\n", t.sort_index(level=[0, 1], sort_remaining=False).to_string())


if __name__ == "__main__":
    main()
