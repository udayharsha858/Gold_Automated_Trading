"""Test the rules in docs/luxalgo_layout_test_plan.md. python -m goldbot.luxlayout [results.csv]"""
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from .confluence import COSTS, COVER, FLAT, HOLD, OPEN, SHUT, prepare, results, rsi
from .data import load
from .movement import true_range
from .points import load_m1
from .scalp_v2 import CHARTS, PERIODS

ENTRIES = ("lux", "dip", "push", "turn", "all", "random")
EXITS = ("move", "cross", "target", "tracer")
PER_DAY, REWARD = 5, 1.5
RISKS = (0.0025, 0.005, 0.01, 0.02)


def follow(close: np.ndarray, room: np.ndarray) -> np.ndarray:
    """A line that moves only as far as needed to stay within `room` of the close."""
    out, line = np.empty(len(close)), close[0]
    for i, (c, r) in enumerate(zip(close, room)):
        if c - line > r:
            line = c - r
        elif line - c > r:
            line = c + r
        out[i] = line
    return out


def heading(line: np.ndarray) -> np.ndarray:
    """Direction of the line's last move."""
    step = pd.Series(np.sign(np.diff(line, prepend=line[0])))
    return step.where(step != 0).ffill().fillna(0).astype(int).to_numpy()


def features(bars: pd.DataFrame, seconds: int) -> pd.DataFrame:
    d = prepare(bars, seconds)
    c, tr = d.close.to_numpy(), true_range(d.high, d.low, d.close)
    d["atr"], slow = (tr.ewm(alpha=1 / n, adjust=False).mean().to_numpy() for n in (14, 200))
    d["R"] = 2.5 * slow
    stretch = ((d.close - d.close.ewm(span=7, adjust=False).mean()) / d.atr).to_numpy()
    before = lambda v: np.r_[0, v[:-1]]
    d["lux"] = np.where((stretch < -1.17) & (before(stretch) >= -1.17), 1, np.where((stretch > 1.17) & (before(stretch) <= 1.17), -1, 0))
    catcher = follow(c, 1.75 * d.atr.to_numpy())
    d["catch"], d["trace"] = heading(catcher), heading(follow(c, 2.5 * slow))
    d["step"] = np.sign(np.diff(catcher, prepend=c[0])).astype(int)
    d["rsi"] = rsi(d.close)
    way = d.way.to_numpy()
    with_trend = lambda v: np.where(v == way, v, 0)
    d["dip"], d["push"] = with_trend(d.lux.to_numpy()), with_trend(-d.lux.to_numpy())
    d["turn"] = np.where((d.catch != before(d.catch)) & (d.catch == d.trace), with_trend(d.catch.to_numpy()), 0)
    d["all"] = np.where((d.dip != 0) | (d.turn != 0) | ((d.choch == way) | (d.day_break == way)), way, 0)
    d.loc[d.index[:400], list(ENTRIES)] = 0
    return d


def signals(m: dict, d: pd.DataFrame, entry: str) -> list:
    """Each signal in trading hours: index, side, first minute, last minute of the day."""
    t, ends, day, minute = m["t"], *(d[k].to_numpy() for k in ("end", "day", "minute"))
    side = np.where((minute >= OPEN) & (minute <= SHUT), d[entry].to_numpy(), 0)
    out = []
    for i in np.flatnonzero(side):
        j, last = int(np.searchsorted(t, ends[i])), int(np.searchsorted(t, day[i] * 86400 + FLAT * 60)) - 1
        if j < len(t) and t[j] - ends[i] <= 300 and last > j:
            out.append((i, int(side[i]), j, last))
    return out


def arrays(m: dict, d: pd.DataFrame) -> dict:
    return {**{k: d[k].to_numpy() for k in ("end", "day", "close", "atr", "R", "rsi", "step", "trace")},
            "starts": np.append(np.searchsorted(m["t"], d.end), len(m["t"]))}


def follow_trade(m: dict, a: dict, i: int, s: int, j: int, last: int, exit_: str, wider: tuple = (0.0, 0.0), pause: np.ndarray | None = None) -> tuple:
    """One trade from its first minute to its exit. Returns the exit minute and the row. No change to the trade in a minute marked in `pause`."""
    t, o, h, l, c = (m[k] for k in ("t", "open", "high", "low", "close"))
    ends, close, atr, r, step, trace, starts = (a[k] for k in ("end", "close", "atr", "rsi", "step", "trace", "starts"))
    p, R = o[j], float(a["R"][i])
    W = R + wider[0 if s == 1 else 1]
    stop, goal, why, x, strong = p - s * W, p + s * REWARD * R, "stop loss", None, False
    good_side, bad_side = (h, l) if s == 1 else (l, h)
    k, first = i + 1, j
    while x is None:
        end = min(int(starts[k]) - 1, last) if k < len(ends) else last
        for q in range(first, end + 1):
            if (bad_side[q] - stop) * s <= 0:
                x, price, limit = q, (min if s == 1 else max)(o[q], stop), False
                break
            if exit_ == "target" and t[q] >= t[j] + HOLD and (good_side[q] - goal) * s >= 0:
                x, price, limit, why = q, goal, True, "target"
                break
        if x is not None:
            break
        if end >= last or k >= len(ends):
            x, price, limit, why = last, c[last], False, "end of day"
            break
        if end >= first and (pause is None or not pause[end + 1]):
            gain, power = (close[k] - p) * s, r[k] if s == 1 else 100 - r[k]
            if exit_ == "move":
                strong |= power >= 55
                if gain > COVER and (step[k] == -s or strong and power < 50):
                    why = "movement weak"
                elif gain >= R and (p + s * COVER - stop) * s > 0:
                    stop = p + s * COVER
            elif exit_ == "cross" and (close[k] - close[i]) * s >= 1.5 * atr[k] and power >= 50:
                why = "exit cross"
            elif exit_ == "tracer" and trace[k] == -s and trace[k - 1] == s:
                why = "tracer turned"
            if why != "stop loss":
                x, price, limit = end, c[end], False
                break
        first, k = max(end + 1, first), k + 1
    best = max(0.0, ((good_side[j:x] - p) * s).max()) if x > j else 0.0
    return x, (m["utc"][j], m["utc"][x], a["day"][i], s, p, price, W, limit, best, why, int(t[x] - t[j]))


COLUMNS = ["entry_time", "exit_time", "day", "side", "entry", "exit", "R", "limit_out", "best", "why", "held"]


def simulate(m: dict, d: pd.DataFrame, entry: str, exit_: str, wider: tuple = (0.0, 0.0)) -> pd.DataFrame:
    """`wider` moves the stop of buys and of sells further away, in dollars."""
    a, free, today, count, rows = arrays(m, d), 0, None, 0, []
    for i, s, j, last in signals(m, d, entry):
        if a["day"][i] != today:
            today, count = a["day"][i], 0
        if j < free or count >= PER_DAY:
            continue
        x, row = follow_trade(m, a, i, s, j, last, exit_, wider)
        rows.append(row)
        count += 1
        free = x + 1
    return pd.DataFrame(rows, columns=COLUMNS)


def rate(x: pd.DataFrame, cost: str, days: int) -> dict:
    r, _ = results(x, cost)
    return {"trades": len(x), "a_day": round(len(x) / days, 1), "win": round((r > 0).mean() * 100, 1), "avg_win": round(r[r > 0].mean(), 2),
            "avg_loss": round(r[r <= 0].mean(), 2), "pf": round(r[r > 0].sum() / -r[r <= 0].sum(), 3), "avg_r": round(r.mean(), 3),
            "t": round(r.mean() / r.std() * len(r) ** 0.5, 2), "minutes": round(x.held.median() / 60)}


def account(x: pd.DataFrame, r: np.ndarray, risk: float, calendar: np.ndarray, cap: float = 0.03) -> dict:
    """Days at +2% and +3%, and one-phase accounts opened each month: +8% wins, 8% total or 4% daily loss ends it."""
    order = [[] for _ in calendar]
    for k, v in zip(np.searchsorted(calendar, x.day), r):
        order[k].append(v)

    def one_day(rs):
        g = 0.0
        for v in rs:
            if g >= cap - 1e-9 or g - risk * 1.05 <= -0.04:       # done at +3%; no trade that could take the day past -4%
                break
            g += min(risk * v, cap - g) if risk * v > cap - g else risk * v
        return g
    g = np.array([one_day(rs) for rs in order])
    month = pd.to_datetime(calendar, unit="D").to_period("M")
    ends, took = [], []
    for a in np.flatnonzero(np.r_[True, month[1:] != month[:-1]]):
        total = np.cumsum(g[a:])                                  # percent of the starting balance
        won, lost = (int(v.argmax()) if v.any() else 10 ** 9 for v in (total >= 0.08, total <= -0.08))
        lost = min(lost, int((g[a:] <= -0.04).argmax()) if (g[a:] <= -0.04).any() else 10 ** 9)
        if won == lost:
            continue                                              # still open at the end of the data
        ends.append(won < lost)
        if won < lost:
            took.append(won + 1)
    return {"risk_%": risk * 100, "days_2%": round((g >= 0.02 - 1e-9).mean() * 100, 1), "days_3%": round((g >= cap - 1e-9).mean() * 100, 1),
            "days_-2%": round((g <= -0.02).mean() * 100, 1), "average_day_%": round(g.mean() * 100, 3), "accounts": len(ends),
            "reached_+8%": sum(ends), "lost_first": len(ends) - sum(ends), "days_to_+8%": int(np.median(took)) if took else None}


def test(chart: str) -> tuple[list, list]:
    m, d, rows, risk = load_m1(), features(load(), CHARTS[chart]), [], []
    for entry in ENTRIES:
        for exit_ in EXITS:
            x = simulate(m, d, entry, exit_)
            when = pd.to_datetime(x.entry_time, unit="s")
            for period, (a, b) in PERIODS.items():
                part = x[(when >= a) & (when < b)]
                calendar = np.unique(d.day[(d.index >= a) & (d.index < b)])
                calendar = calendar[pd.to_datetime(calendar, unit="D").dayofweek < 5]
                for cost in COSTS:
                    rows.append({"entry": entry, "exit": exit_, "chart": chart, "period": period, "cost": cost, **rate(part, cost, len(calendar))})
                if period in ("all", "2024-2026"):
                    r, _ = results(part, "bright")
                    risk += [{"entry": entry, "exit": exit_, "chart": chart, "period": period, **account(part, r, v, calendar)} for v in RISKS]
    return rows, risk


def main() -> None:
    load_m1()
    with ProcessPoolExecutor(2) as pool:
        done = list(pool.map(test, CHARTS))
    table, risk = (pd.DataFrame(sum(x, [])) for x in zip(*done))
    if len(sys.argv) > 1:
        table.to_csv(sys.argv[1], index=False)
        risk.to_csv(sys.argv[1].replace(".csv", "_risk.csv"), index=False)
    key = ["entry", "exit", "chart"]
    pf, t = (table.pivot(index=key, columns=["period", "cost"], values=v) for v in ("pf", "t"))
    ok = pd.Series(True, index=pf.index)
    for period, need in (("2009-2018", 3.4), ("2019-2026", 1.7)):
        ok &= (pf[(period, "bright")] >= 1.10) & (pf[(period, "double")] > 1) & (t[(period, "bright")] >= need)
    pd.set_option("display.width", 250, "display.max_columns", 50, "display.max_rows", 500)
    print("passed:", list(ok[ok].index))
    show = table[table.period.isin(["2009-2018", "2019-2026", "2024-2026"]) & (table.cost == "bright")]
    print(show.pivot(index=key, columns="period", values=["a_day", "win", "pf", "avg_r", "t"]).to_string())
    print("no costs, all years\n", table[(table.period == "all") & (table.cost == "free")].set_index(key)[["trades", "win", "pf", "t"]].to_string())
    weaker = pf[[("2009-2018", "bright"), ("2019-2026", "bright")]].min(axis=1).sort_values(ascending=False)
    weaker = weaker[weaker.index.get_level_values(0) != "random"]
    print("weaker period\n", weaker.head(6).to_string())
    for k in weaker.index[:2]:
        print("\n", k, "\n", risk.set_index(key).loc[[k]].to_string())


if __name__ == "__main__":
    main()
