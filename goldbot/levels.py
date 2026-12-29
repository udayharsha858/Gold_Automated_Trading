"""Test the rules in docs/levels_test_plan.md. python -m goldbot.levels [results.csv] [all]"""
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from .confluence import COSTS, COVER, FLAT, HOLD, OPEN, SHUT, results
from .data import load
from .luxlayout import PER_DAY, RISKS, account, features, rate
from .points import load_m1
from .scalp_v2 import CHARTS, PERIODS

SIGNALS, ENTRIES, EXITS = ("lux", "dip", "random"), {"market": 0.0, "near": 0.8, "touch": 1.0}, ("tp1", "tp2", "hold")
STOP, NONE = 2.1, 10 ** 9


def first(hit: np.ndarray) -> int:
    return int(hit.argmax()) if hit.any() else NONE


def setups(m: dict, d: pd.DataFrame, signal: str, all_hours: bool = False):
    """Each signal in trading hours: index, side, first minute, last minute of the day. With all_hours any time, up to five trading days."""
    ends, day, minute = (d[k].to_numpy() for k in ("end", "day", "minute"))
    side = np.where(all_hours | (minute >= OPEN) & (minute <= SHUT), d[signal].to_numpy(), 0)
    on = np.flatnonzero(side)
    starts = np.searchsorted(m["t"], ends[on])
    lasts = np.searchsorted(m["t"], day[on] * 86400 + FLAT * 60) - 1
    if all_hours:
        lasts = np.minimum(starts + 5 * 1380, len(m["t"]) - 1)
    for i, j, last in zip(on, starts, lasts):
        if j < len(m["t"]) and m["t"][j] - ends[i] <= 300 and last > j:
            yield i, int(side[i]), int(j), int(last)


def simulate(m: dict, d: pd.DataFrame, signal: str, entry: str, exit_: str, all_hours: bool = False) -> pd.DataFrame:
    t, o, h, l, c = (m[k] for k in ("t", "open", "high", "low", "close"))
    ends, day, close, D_, step = (d[k].to_numpy() for k in ("end", "day", "close", "R", "step"))
    free, today, count, rows = 0, None, 0, []
    for i, s, j, last in setups(m, d, signal, all_hours):
        if j < free:
            continue
        if day[i] != today:
            today, count = day[i], 0
        if count >= PER_DAY and not all_hours:
            continue
        e, D = close[i], float(D_[i])
        good, bad = (h, l) if s == 1 else (l, h)
        stop, tp1, tp2 = e - s * STOP * D, e + s * D, e + 2 * s * D
        at = j
        p = o[j]
        if ENTRIES[entry]:
            want = e - s * ENTRIES[entry] * D
            a, b = first((bad[j:last] - want) * s <= 0), first((good[j:last] - tp1) * s >= 0)
            if a > b or a == NONE:
                free = j + min(b, last - j)
                continue
            at = j + a
            p = (min if s == 1 else max)(o[at], want)
        if (p - stop) * s <= 0 or (tp1 - p) * s <= 0:
            continue
        R = (p - stop) * s
        begin = at + 1 if ENTRIES[entry] else at                      # the target can only count after a waiting order has filled
        begin = max(begin, int(np.searchsorted(t, t[at] + HOLD)))
        lost = first((bad[at:last + 1] - stop) * s <= 0) + at
        won1, won2 = (first((good[begin:last + 1] - v) * s >= 0) + begin for v in (tp1, tp2))
        goal, name = (won2, "TP2") if exit_ == "tp2" else (won1, "TP1")
        if lost <= goal and lost < NONE:
            x, why, limit = lost, "stop beyond SL2", False
            price = (min if s == 1 else max)(o[x], stop)
        elif goal >= NONE:
            x, price, why, limit = last, c[last], "end of day", False
        elif exit_ != "hold":
            x, price, why, limit = goal, tp2 if exit_ == "tp2" else tp1, name, True
        else:
            safe = p + s * COVER
            back = first((bad[goal + 1:last + 1] - safe) * s <= 0) + goal + 1
            won2 = first((good[goal:last + 1] - tp2) * s >= 0) + goal
            k = np.arange(np.searchsorted(ends, t[goal], side="right"), np.searchsorted(ends, t[last], side="right"))
            k = k[(step[k] == -s) & ((close[k] - safe) * s > 0)]
            weak = int(np.searchsorted(t, ends[k[0]])) - 1 if len(k) else NONE
            x = min(back, won2, weak, last)
            price, why, limit = ((safe, "back to entry after TP1", False) if x == back else (tp2, "TP2", True) if x == won2
                                 else (c[x], "movement weak after TP1", False) if x == weak else (c[last], "end of day", False))
            if x == back:
                price = (min if s == 1 else max)(o[x], safe)
        best = max(0.0, ((good[at:x] - p) * s).max()) if x > at else 0.0
        rows.append((m["utc"][at], m["utc"][x], day[i], s, p, price, R, limit, best, why, int(t[x] - t[at])))
        count += 1
        free = x + 1
    return pd.DataFrame(rows, columns=["entry_time", "exit_time", "day", "side", "entry", "exit", "R", "limit_out", "best", "why", "held"])


def pattern(m: dict, d: pd.DataFrame, signal: str, all_hours: bool = False) -> pd.DataFrame:
    """Every signal on its own, one row: what came first. No costs, no trade limits; until the end of the day."""
    h, l = m["high"], m["low"]
    close, D_ = d.close.to_numpy(), d.R.to_numpy()
    rows = []
    for i, s, j, last in setups(m, d, signal, all_hours):
        good, bad = (h, l) if s == 1 else (l, h)
        up, down = (good[j:last] - close[i]) * s / D_[i], (bad[j:last] - close[i]) * s / D_[i]
        sl1, sl2, tp1, tp2 = first(down <= -1), first(down <= -STOP), first(up >= 1), first(up >= 2)
        back = tp1 + first(down[tp1:] <= 0) if tp1 < NONE else NONE
        rows.append((m["utc"][j], sl1 < tp1, sl1 < NONE and sl1 < tp1 and tp1 < sl2, sl1 < tp1 and sl2 < tp1, tp1 < sl2, sl2 < tp1, tp1 < sl2 and tp2 < NONE and tp2 < back,
                     tp1 < sl2 and back < NONE and back <= tp2))
    return pd.DataFrame(rows, columns=["time", "touch", "touch_tp1", "touch_sl2", "tp1", "sl2", "tp1_tp2", "tp1_back"])


def shares(x: pd.DataFrame) -> dict:
    n = x.sum(numeric_only=True)
    return {"signals": len(x), "touch_SL1_first_%": round(100 * n.touch / len(x)), "then_TP1_%": round(100 * n.touch_tp1 / n.touch), "then_SL2_%": round(100 * n.touch_sl2 / n.touch),
            "TP1_before_SL2_%": round(100 * n.tp1 / len(x)), "SL2_first_%": round(100 * n.sl2 / len(x)), "TP2_after_TP1_%": round(100 * n.tp1_tp2 / n.tp1),
            "back_after_TP1_%": round(100 * n.tp1_back / n.tp1)}


def test(chart: str, all_hours: bool = False) -> tuple[list, list, list]:
    m, d, rows, risk, seen = load_m1(), features(load(), CHARTS[chart]), [], [], []
    for signal in SIGNALS:
        x = pattern(m, d, signal, all_hours)
        when = pd.to_datetime(x.time, unit="s")
        for period in ("all", "2024-2026"):
            a, b = PERIODS[period]
            seen.append({"signal": signal, "chart": chart, "period": period, **shares(x[(when >= a) & (when < b)])})
        for entry in ENTRIES:
            for exit_ in EXITS:
                x = simulate(m, d, signal, entry, exit_, all_hours)
                at = pd.to_datetime(x.entry_time, unit="s")
                key = {"signal": signal, "entry": entry, "exit": exit_, "chart": chart}
                for period, (a, b) in PERIODS.items():
                    part = x[(at >= a) & (at < b)]
                    calendar = np.unique(d.day[(d.index >= a) & (d.index < b)])
                    calendar = calendar[pd.to_datetime(calendar, unit="D").dayofweek < 5]
                    rows += [{**key, "period": period, "cost": cost, **rate(part, cost, len(calendar))} for cost in COSTS]
                    if period in ("all", "2024-2026"):
                        r, _ = results(part, "bright")
                        risk.append({**key, "period": period, **account(part, r, RISKS[0], calendar)})
    return rows, risk, seen


def main() -> None:
    load_m1()
    with ProcessPoolExecutor(2) as pool:
        table, risk, seen = (pd.DataFrame(sum(x, [])) for x in zip(*pool.map(test, CHARTS, ["all" in sys.argv] * 2)))
    if len(sys.argv) > 1:
        table.to_csv(sys.argv[1], index=False)
        risk.to_csv(sys.argv[1].replace(".csv", "_risk.csv"), index=False)
        seen.to_csv(sys.argv[1].replace(".csv", "_seen.csv"), index=False)
    key = ["signal", "entry", "exit", "chart"]
    pf, t = (table.pivot(index=key, columns=["period", "cost"], values=v) for v in ("pf", "t"))
    ok = pd.Series(True, index=pf.index)
    for period, need in (("2009-2018", 3.4), ("2019-2026", 1.7)):
        ok &= (pf[(period, "bright")] >= 1.10) & (pf[(period, "double")] > 1) & (t[(period, "bright")] >= need)
    pd.set_option("display.width", 280, "display.max_columns", 60, "display.max_rows", 500)
    print("passed:", list(ok[ok].index))
    print(seen.to_string(index=False))
    show = table[table.cost == "bright"]
    print(show[show.period != "2026"].pivot(index=key, columns="period", values=["pf", "t"]).to_string())
    print(show[show.period.isin(["2024-2026", "all"])].pivot(index=key, columns="period", values=["trades", "a_day", "win", "avg_win", "avg_loss"]).to_string())
    print("no costs\n", table[(table.cost == "free") & (table.period == "all")].set_index(key)[["win", "pf", "t"]].to_string())


if __name__ == "__main__":
    main()
