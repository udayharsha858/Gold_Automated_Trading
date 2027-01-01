"""Which daily profit cap brings a payout at FundYourFX when no day may make over 25% of it. python -m goldbot.best_day

From $48,385.45 at 0.35% risk, zero spread and commission, $0.10 slippage a fill, trades closed around news. The bots stop at $47,300 and 3.6% a day. A payout needs six trading days, $150 above $50,000 and a best day of
at most 25% of what is above $50,000. One start each week of 2022 to November 2025, each for at most a year. A trade counts on the day it closes (22:00 UTC), as the bots count.
Two ways to count, as the firm's is not known: "all days" since the bots start, or only the part of each day's profit that lies "above $50,000"."""
import sys

import numpy as np
import pandas as pd

from . import fundyourfx as f, levels_filter as sl1, luxlayout as lux
from .confluence import COSTS
from .data import load
from .news_pause import exact, pauses
from .one_trade import together
from .points import load_m1
from .spread_stop import cheap

NOW, SHARE, LEAST, FLOOR, FIRM = 48_385.45, 0.25, 150.0, 47_300.0, 47_000.0


def trades(spread: float = 0.0, same_day: bool = False, alone: bool = False) -> list:
    """same_day: no trade is open and none opens from 16:30 to 18:00 New York time. alone: only the Trend bot."""
    m, bars = load_m1(), load()
    COSTS["fyfx"] = (spread, 0.10)
    d5, d15 = lux.features(bars, 300), sl1.lines(lux.features(bars, 900), level=25)
    d5, d15 = cheap(d5, "dip", d5.R, spread + 0.28), cheap(d15, "lux", 1.1 * d15.R, spread + 0.28)
    d15 = d15.iloc[:0] if alone else d15
    shut, minute = pauses(m["t"], exact(), 7, 6), m["t"] % 86400 // 60
    if same_day:
        shut = shut | (minute >= 1410) | (minute < 60)
    out = f.prepare(m, d15, *together(m, d5, d15, pause=shut, remove=True, flat=shut), cost="fyfx")
    assert all(p["out"] <= q["in"] for p, q in zip(out, out[1:]))      # one trade at a time
    return out


def payout(x: list, cap: float, above: bool, late: bool = False, risk: float = 0.35, plan: bool = False, above_risk: float = 0.0) -> dict:
    """cap: the day ends at this profit in $, 0 = only the bots' usual 3%. above: count only profit above $50,000. late: the cap starts once the balance is there.
    plan: no cap below $50,000 (or `cap`), then the best day so far, and the account stops at four times that day above $50,000.
    above_risk: the risk in % while the balance is at $50,000 or more, 0 = the same."""
    if not x:
        return {"state": "open", "over": False}                        # no signal was cheap enough
    balance = start = NOW
    today, first, over, days, traded = None, x[0]["in"], False, {}, set()

    def top() -> float:                                                # balance at which the day ends
        if plan:
            best, top = max(days.values(), default=0.0), start + (min(cap, start * 0.03) if cap else start * 0.03)
            if balance >= f.START and best > 0:
                top = min(top, start + max(best, LEAST * SHARE))
            return top
        return start + (start * 0.03 if not cap or late and start < f.START else min(cap, start * 0.03))

    def goal() -> float:
        best = max(days.values(), default=0.0)
        level = f.START + max(LEAST, best / SHARE)
        return level + 5 if plan and len(traded) >= 6 and level <= start + best else np.inf      # not when today would become the best day
    for v in x:
        d = int(f.day_of(v["in"]))
        if d != today:
            today, start = d, balance
        money = balance * (above_risk if above_risk and balance >= f.START else risk) / 100 * v["part"]
        if balance - money < FLOOR:
            return {"state": "stopped", "over": over}
        if balance - money < start * (1 - 0.9 * f.DAILY) or balance >= top() - min(top() * 0.0005, (top() - start) * 0.1):
            continue
        traded.add(d)
        r = None
        for d in sorted(v["worst"]):
            if d != today:
                today, start = d, balance
            if balance + money * v["worst"][d] <= max(FIRM, start * (1 - f.DAILY)):
                return {"state": "broke", "over": over}
            room = (min(top(), goal()) - balance) / money
            if v["best"][d] >= room:
                r = max(room, v["open"][d])                            # a new day can begin past the limit
                break
        new = balance + money * (v["r"] if r is None else r)
        days[today] = days.get(today, 0.0) + (max(new, f.START) - max(balance, f.START) if above else new - balance)
        balance = new
        profit = balance - f.START
        over |= profit >= LEAST
        if len(traded) >= 6 and profit >= LEAST and max(days.values()) <= SHARE * profit:
            return {"state": "paid", "money": profit, "days": (v["out"] - first) / 86400, "over": True}
    return {"state": "open", "over": over}


def plans() -> None:
    """Uday's plan next to no cap and $150 a day, each with and without closing every trade on its own day."""
    rows = []
    for spread in (0.0, 0.2):
        for same, alone in ((False, False), (True, False), (True, True)):
            t = trades(spread, same, alone)
            for name, more in (("no cap", {"cap": 0}), ("$150 a day", {"cap": 150}), ("$250 a day", {"cap": 250}), ("Uday's plan", {"cap": 0, "plan": True}), *((f"plan, ${k:,} a day below", {"cap": k, "plan": True}) for k in (1000, 750, 500, 400, 300, 250, 150)),
                               *((f"plan, ${k:,} below, 0.5% above", {"cap": k, "plan": True, "above_risk": 0.5}) for k in (1000, 400, 250))):
                done = []
                for begin in pd.date_range("2022-01-03", "2025-11-10", freq="7D"):
                    a, b = begin.timestamp(), (begin + pd.DateOffset(years=1)).timestamp()
                    done.append({"money": 0.0, **payout([v for v in t if a <= v["in"] < b], above=False, **more), "year": begin.year})
                y = pd.DataFrame(done)
                p = y[y.state == "paid"]
                rows.append({"spread": spread, "way": name, "same-day close": same, "bots": "Trend only" if alone else "both", "paid_%": round(len(p) / len(y) * 100), **{f"{k}_%": round((y.state == k).mean() * 100) for k in ("stopped", "broke", "open")},
                             "reached $50,150_%": round(y.over.mean() * 100), "days": p.days.median() if len(p) else None, "payout_$": p.money.median(), "average of all starts_$": p.money.sum() / len(y),
                             "paid_% by start year": " ".join(f"{k}:{(g.state == 'paid').mean() * 100:.0f}" for k, g in y.groupby("year"))})
            x = pd.DataFrame([{k: v[k] for k in ("bot", "r", "part")} for v in t if 1640995200 <= v["in"]])
            x["r"] *= x.part
            print(f"spread {spread}, same-day close {same}, Trend only {alone}:", {k: (len(g), round(g.r.sum(), 1), round(g.r.max(), 1)) for k, g in x.groupby("bot")}, "(trades since 2022, total and best in full losses)")
    pd.set_option("display.width", 260, "display.max_columns", 20)
    print(pd.DataFrame(rows).round({"days": 0, "payout_$": 0, "average of all starts_$": 0}).to_string(index=False))


def main() -> None:
    if "plan" in sys.argv:
        return plans()
    spread = float(sys.argv[1]) if len(sys.argv) > 1 else 0.0
    t, rows = trades(spread), []
    for above in (False, True):
        for late in (False, True):
            for cap in (0, 100, 150, 200, 250, 300, 400, 500, 750, 1000):
                if late and not cap:
                    continue
                done = []
                for begin in pd.date_range("2022-01-03", "2025-11-10", freq="7D"):
                    a, b = begin.timestamp(), (begin + pd.DateOffset(years=1)).timestamp()
                    done.append({**payout([v for v in t if a <= v["in"] < b], cap, above, late), "year": begin.year})
                y = pd.DataFrame(done)
                p = y[y.state == "paid"]
                rows.append({"days counted": "above $50,000" if above else "all", "cap from": "$50,000" if late else "start", "cap_$": cap or "none", "paid_%": round(len(p) / len(y) * 100), **{f"{k}_%": round((y.state == k).mean() * 100) for k in ("stopped", "broke", "open")},
                             "reached $50,150_%": round(y.over.mean() * 100), "days": p.get("days", pd.Series(dtype=float)).median(), "payout_$": p.get("money", pd.Series(dtype=float)).median(),
                             "average of all starts_$": p.get("money", pd.Series([0.0])).sum() / len(y), "paid_% by start year": " ".join(f"{k}:{(g.state == 'paid').mean() * 100:.0f}" for k, g in y.groupby("year"))})
    pd.set_option("display.width", 260, "display.max_columns", 20)
    print(pd.DataFrame(rows).round(0).to_string(index=False))


if __name__ == "__main__":
    main()
