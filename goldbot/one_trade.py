"""The two demo bots on one account, with and without the rule "no new trade while a gold trade is open". python -m goldbot.one_trade

A waiting SL1 limit order stays and may fill next to a Trend trade. While a trade is open, no new SL1 order is placed; the signal waits, and is dropped if price touches SL1 first."""
import numpy as np
import pandas as pd

from . import levels_filter as sl1, luxlayout as lux
from .confluence import results
from .data import load
from .levels import setups
from .points import load_m1
from .spread_stop import cheap


def together(m: dict, d5: pd.DataFrame, d15: pd.DataFrame, rule: bool = True, pause: np.ndarray | None = None, remove: bool = False, flat: np.ndarray | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    # pause: for each minute, True when nothing may be placed or changed (news). An order that waits stays and may fill
    # remove: a waiting order is taken away while another trade is open and during a pause, so it never fills then
    # flat: for each minute, True when no trade may be open (news, end of the day): a trade closes at the first price of such a minute
    pause = np.zeros(len(m["t"]), bool) if pause is None else pause
    shut = None if flat is None else np.flatnonzero(flat)

    def cut(at: int, x: int, row: tuple) -> tuple:
        q = np.searchsorted(shut, at + 1)
        if q >= len(shut) or shut[q] >= x:
            return x, row
        q, k = int(shut[q]), lux.COLUMNS.index
        row = list(row)
        row[k("exit_time")], row[k("exit")], row[k("limit_out")], row[k("held")] = m["utc"][q], m["open"][q], False, int(m["t"][q] - m["t"][at])
        row[k("why")] = "closed early"
        return q, tuple(row)
    a5, a15, t = lux.arrays(m, d5), sl1.arrays(d15), m["t"]
    trend, touch, trend_open, touch_open = [], [], [], []
    queue, today, count, free5, free15 = lux.signals(m, d5, "dip"), None, 0, 0, 0
    at_queue = 0

    def trend_until(minute: int) -> None:
        nonlocal at_queue, today, count, free5
        while at_queue < len(queue) and queue[at_queue][2] <= minute:
            i, s, j, last = queue[at_queue]
            at_queue += 1
            if a5["day"][i] != today:
                today, count = a5["day"][i], 0
            if pause[j] or j < free5 or count >= lux.PER_DAY or rule and any(p < j <= q for p, q in touch_open[-2:]):
                continue
            x, row = lux.follow_trade(m, a5, i, s, j, last, "move", pause=pause)
            if shut is not None:
                x, row = cut(j, x, row)
            trend.append(row)
            trend_open.append((j, x))
            count, free5 = count + 1, x + 1

    for i, s, j, last in setups(m, d15, "lux", True):
        if j < free15:
            continue
        done, row = sl1.one(m, a15, i, s, j, last, "di", "tp2")
        if row:
            at, x = (int(np.searchsorted(m["utc"], v)) for v in row[:2])
            trend_until(at)
            wait = np.arange(j, at + 1)
            k = np.searchsorted(a15["end"], t[wait], side="right") - 1
            bad = (a15["support"][k] == -s) | (a15["trend"][k] == -s)
            bad &= ~pause[wait]
            begin = int(np.flatnonzero(bad)[-1]) + 1 if bad.any() else 0             # the order was last taken away here
            clear = np.ones(len(wait), bool)
            for p, q in reversed(trend_open):
                if q < j:
                    break
                clear[(wait >= p) & (wait <= q)] = False
            clear = (clear | (not rule)) & ~pause[wait]
            busy = pause[at] or any(p <= at <= q for p, q in trend_open[-5:])
            if not clear[begin:].any() or remove and busy:
                done, row = at + 1, None                                              # touched while no order could be placed
            else:
                if shut is not None:
                    x, row = cut(at, x, row)
                    done = x + 1
                touch.append(row)
                touch_open.append((at, x))
        free15 = done
    trend_until(len(t))
    return pd.DataFrame(trend, columns=lux.COLUMNS), pd.DataFrame(touch, columns=sl1.COLUMNS)


def main(risk: float = 0.5) -> None:
    m, bars = load_m1(), load()
    d5, d15 = lux.features(bars, 300), sl1.lines(lux.features(bars, 900), level=25)
    d5, d15 = cheap(d5, "dip", d5.R), cheap(d15, "lux", 1.1 * d15.R)
    rows = []
    for rule in (False, True):
        a, b = together(m, d5, d15, rule)
        if not rule:
            assert a.equals(lux.simulate(m, d5, "dip", "move")) and b.equals(sl1.simulate(m, d15, "di", "tp2"))
        for x, name in ((a, "Trend"), (b, "SL1")):
            x["r"], x["rule"], x["when"] = results(x, "bright")[0], name, pd.to_datetime(x.entry_time, unit="s")
        both = pd.concat([a, b]).sort_values("exit_time")
        for since in ("2009", "2022", "2024", "2026"):
            for name, x in (("Trend", a), ("SL1", b), ("both", both)):
                x = x[x.when >= since]
                total = x.r.cumsum() * risk
                pair = sum(((b.entry_time < q) & (b.exit_time > p)).any() for p, q in zip(a.entry_time[a.when >= since], a.exit_time[a.when >= since])) if name == "both" else None
                rows.append({"one trade": rule, "since": since, "bot": name, "trades": len(x), "won_%": round((x.r > 0).mean() * 100), "PF": round(x.r[x.r > 0].sum() / -x.r[x.r <= 0].sum(), 2),
                             "total_%": round(x.r.sum() * risk, 1), "deepest fall_%": round((np.maximum(total.cummax(), 0) - total).max(), 1), "Trend trades beside an SL1 trade": pair})
    pd.set_option("display.width", 250, "display.max_columns", 20)
    print(pd.DataFrame(rows).sort_values(["since", "bot"], kind="stable").to_string(index=False))


if __name__ == "__main__":
    main()
