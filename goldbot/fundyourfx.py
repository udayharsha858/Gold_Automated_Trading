"""Both demo bots on a FundYourFX Instant Classic account of $50,000. python -m goldbot.fundyourfx

Rules from help.fundyourfx.com, read 1 Jan 2027: daily loss 4% of the last end-of-day balance with open losses, day from 22:00 UTC; total loss 6% static; no trade opened around red news; no hedging;
six trading days and $150 for a payout, asked for weekly. Review sites only: no day above 25% of the profit of a payout. The bots stop a quarter earlier, at 3% and 4.5%, and a day at +3%.
One account starts each month of 2022 to 2025 and runs for twelve months. Assumed: each payout takes the whole profit, the floor stays. Costs as in the other tests: $0.28 spread and commission, $0.10 slippage a fill."""
import sys

import numpy as np
import pandas as pd

from . import levels_filter as sl1, luxlayout as lux
from .confluence import COSTS, results
from .data import load
from .news_pause import AHEAD, exact, pauses
from .one_trade import together
from .points import load_m1
from .spread_stop import cheap

START, DAILY, TOTAL, SAFETY, CAP = 50_000.0, 0.04, 0.06, 0.25, 0.03


def day_of(utc):
    return (utc - 22 * 3600) // 86400


def prepare(m: dict, d15: pd.DataFrame, a: pd.DataFrame, b: pd.DataFrame, cost: str = "bright", flat: np.ndarray | None = None) -> list:
    """Each trade with its result and the worst open result on each firm day, in units of the full planned loss.
    flat: minutes in which no trade may be open (news): a trade closes at the first price of such a minute. Signals that could then have been taken are left out."""
    end, way = sl1.arrays(d15)["end"], d15.way.to_numpy()
    out = []
    for x, name in ((a, "Trend"), (b, "SL1")):
        r, full = results(x, cost)
        r = r.copy()
        i, j = (np.searchsorted(m["utc"], x[k]) for k in ("entry_time", "exit_time"))
        half = (way[np.searchsorted(end, m["t"][i], side="right") - 1] == -x.side.to_numpy()) if name == "SL1" else np.zeros(len(x), bool)
        for k, s in enumerate(x.side):
            hit = np.flatnonzero(flat[i[k] + 1:j[k] + 1]) if flat is not None else []
            if len(hit):
                j[k] = i[k] + 1 + hit[0]
                r[k] = max(((m["open"][j[k]] - x.entry.iat[k]) * s - COSTS[cost][0] - 2 * COSTS[cost][1]) / full[k], -1.0)
            bad = (m["low"] if s == 1 else m["high"])[i[k]:j[k] + 1]
            open_ = np.maximum(((bad - x.entry.iat[k]) * s - COSTS[cost][0] - COSTS[cost][1]) / full[k], -1.0)
            days = day_of(m["utc"][i[k]:j[k] + 1])
            worst = {int(d): float(open_[days == d].min()) for d in np.unique(days)}
            worst[int(days[-1])] = min(worst[int(days[-1])], r[k])
            good = ((m["high"] if s == 1 else m["low"])[i[k]:j[k] + 1] - x.entry.iat[k]) * s
            good[-1] = (m["open"][j[k]] - x.entry.iat[k]) * s if j[k] > i[k] else 0.0                   # in the last minute the exit may come first
            net, at = (good - COSTS[cost][0] - COSTS[cost][1]) / full[k], m["open"][i[k]:j[k] + 1]
            best = {int(d): float(net[days == d].max()) for d in np.unique(days)}
            first = {int(d): float(((at[days == d][0] - x.entry.iat[k]) * s - COSTS[cost][0] - 2 * COSTS[cost][1]) / full[k]) for d in np.unique(days)}
            out.append({"bot": name, "in": int(m["utc"][i[k]]), "out": int(m["utc"][j[k]]), "side": int(s), "r": float(r[k]), "part": 0.5 if half[k] else 1.0, "worst": worst, "best": best, "open": first})
    return sorted(out, key=lambda v: v["in"])


def account(trades: list, risk: float, best_day: float | None, trailing: bool = False, keep: float = 0.0, cap: float = CAP, begin: float = START, goal: float = 0.0, safety: float = SAFETY) -> dict:
    """best_day: share of a payout that one day may make, None for no such rule. keep: profit left in the account at a payout.
    begin: balance now, the limits still count from START. goal: stop once the balance is there."""
    balance, peak, today, day_start = begin, START, None, begin
    paid, payouts, traded, days, last, held, lowest, state = 0.0, 0, set(), {}, trades[0]["in"], [], begin, "alive"

    def floors(part):
        return max((peak if trailing else START) - part * TOTAL * START, day_start * (1 - part * DAILY))
    for n in range(len(trades) + 1):
        now = trades[n]["in"] if n < len(trades) else 1 << 60
        for v in sorted([h for h in held if h["out"] <= now], key=lambda h: h["out"]):           # what closed before this entry, day by day
            for d in sorted(v["worst"]):
                if d != today and d > (today or 0):
                    today, day_start = d, balance
                low = balance + v["money"] * v["worst"][d] + sum(min(h["money"] * h["worst"].get(d, 0), 0) for h in held if h is not v)
                lowest = min(lowest, low)
                if low <= floors(1.0):
                    return {"state": "broke the firm's limit", "paid": paid, "payouts": payouts, "lowest": lowest, "when": v["out"]}
            balance += v["money"] * v["r"]
            days[today] = days.get(today, 0.0) + v["money"] * v["r"]
            peak = max(peak, balance)
            held.remove(v)
            if goal and balance >= goal:
                return {"state": "back", "when": v["out"], "lowest": lowest}
            profit = balance - START - keep
            if not held and len(traded) >= 6 and v["out"] - last >= 7 * 86400 and profit >= 150 and (best_day is None or max(days.values()) <= best_day * profit):
                paid, payouts, traded, days, last = paid + profit, payouts + 1, set(), {}, v["out"]
                balance, peak = balance - profit, balance - profit
                day_start = balance
        if n == len(trades):
            break
        v = dict(trades[n])
        d = int(day_of(v["in"]))
        if d != today:
            today, day_start = d, balance
        money = balance * risk / 100 * v["part"]
        if balance - money - sum(h["money"] for h in held) < floors(1 - safety):
            if state == "alive":
                when = v["in"]
            state = "bot stopped" if balance - money < (peak if trailing else START) * 1.0 - (1 - safety) * TOTAL * START else state
            continue
        if balance >= day_start * (1 + cap):
            continue
        state = "alive"
        v["money"] = money
        traded.add(d)
        held.append(v)
    return {"state": state, "paid": paid, "payouts": payouts, "lowest": lowest, "left": balance - START, "when": when if state == "bot stopped" else None}


def comeback(now: float = 48_385.45, goal: float = 50_150.0) -> pd.DataFrame:
    """From the present balance: how often the account gets back to the first payout before the bot has to stop. One start each week of 2022 to November 2025, a year each, no commission."""
    m, bars = load_m1(), load()
    f5, f15 = lux.features(bars, 300), sl1.lines(lux.features(bars, 900), level=25)
    days = np.unique(m["t"] // 86400) * 86400
    usual = np.sort(np.concatenate([days + AHEAD + 30600, days + AHEAD + 36000]))    # 8:30 and 10:00 New York on every day: more news than there is
    rows = []
    for spread in (0.0, 0.20):
        COSTS["fyfx"] = (spread, 0.10)
        d5, d15 = cheap(f5, "dip", f5.R, spread + 0.28), cheap(f15, "lux", 1.1 * f15.R, spread + 0.28)
        plain = pauses(m["t"], exact())
        t = {"stays open": prepare(m, d15, *together(m, d5, d15, pause=plain, remove=True), cost="fyfx")}
        for name, news in (("closes", exact()), ("closes, 8:30 and 10:00 daily", usual)):
            pause = pauses(m["t"], news, 7, 6)
            t[name] = prepare(m, d15, *together(m, d5, d15, pause=pause, remove=True), cost="fyfx", flat=pause)
        for name, safety, risk in [("stays open", a, b) for a in (0.25, 0.10) for b in (0.5, 0.35, 0.25, 0.15, 0.10)] + [(a, 0.10, b) for a in list(t)[1:] for b in (0.35, 0.25)]:
            done = []
            for start in pd.date_range("2022-01-03", "2025-11-10", freq="7D"):
                a, b = start.timestamp(), (start + pd.DateOffset(years=1)).timestamp()
                x = account([v for v in t[name] if a <= v["in"] < b], risk, None, begin=now, goal=goal, safety=safety)
                done.append({**x, "days": (x["when"] - a) / 86400 if x.get("when") else None, "year": start.year})
            x = pd.DataFrame(done)
            back = x[x.state == "back"]
            rows.append({"open trade at news": name, "spread": spread, "bot stops at": round(START * (1 - TOTAL * (1 - safety))), "risk_%": risk, "starts": len(x), "back_%": round(len(back) / len(x) * 100), "bot stopped_%": round((x.state == "bot stopped").mean() * 100),
                         "firm limit_%": round((x.state == "broke the firm's limit").mean() * 100), "still open_%": round((x.state == "alive").mean() * 100), "days back, median": back.days.median().round(), "slowest quarter": back.days.quantile(0.75).round(),
                         "back_% by start year": " ".join(f"{k}:{(g.state == 'back').mean() * 100:.0f}" for k, g in x.groupby("year"))})
    return pd.DataFrame(rows)


def main() -> None:
    pd.set_option("display.width", 260, "display.max_columns", 20)
    if "now" in sys.argv:
        print(comeback().to_string(index=False))
        return
    m, bars = load_m1(), load()
    d5, d15 = lux.features(bars, 300), sl1.lines(lux.features(bars, 900), level=25)
    d5, d15 = cheap(d5, "dip", d5.R), cheap(d15, "lux", 1.1 * d15.R)
    pause = pauses(m["t"], exact())
    sets = {k: [v for v in prepare(m, d15, *together(m, d5, d15, pause=pause, remove=k == "removed")) if v["in"] >= pd.Timestamp("2022").timestamp()] for k in ("left", "removed")}
    hedged = [(p, q) for p in sets["left"] for q in sets["left"] if p["bot"] == "Trend" and q["bot"] == "SL1" and q["in"] < p["out"] and q["out"] > p["in"]]
    print(f"bots as they are: {len(hedged)} times both bots have a trade open, {sum(p['side'] != q['side'] for p, q in hedged)} of them in opposite directions; {len(sets['left'])} trades since 2022")
    t = sets["removed"]
    print(f"waiting order removed while a trade is open and in the news pause: {len(t)} trades; held under 60 s by the minute prices: {sum(v['out'] - v['in'] < 60 for v in t)}")
    rows = []
    for risk in (0.5, 0.25):
        for label, more in (("static, no 25% rule", {"best_day": None}), ("static, 25% rule", {"best_day": 0.25}), ("static, 25% rule, day closes at 2R", {"best_day": 0.25, "cap": 2 * risk / 100}),
                            ("static, 25% rule, $1,500 kept", {"best_day": 0.25, "keep": 1500.0}), ("trailing, 25% rule", {"best_day": 0.25, "trailing": True})):
            done = []
            for start in pd.date_range("2022-01-01", "2025-12-01", freq="MS"):
                a, b = start.timestamp(), (start + pd.DateOffset(years=1)).timestamp()
                done.append(account([v for v in t if a <= v["in"] < b], risk, **more))
            x = pd.DataFrame(done)
            rows.append({"risk_%": risk, "rules": label, "accounts": len(x), **{k: int((x.state == k).sum()) for k in ("broke the firm's limit", "bot stopped", "alive")}, "no payout": int((x.payouts == 0).sum()),
                         "payouts a year": round(x.payouts.mean(), 1), "profit paid, median $": round(x.paid.median()), "average $": round(x.paid.mean()), "lowest balance": round(x.lowest.min())})
    pd.set_option("display.width", 260, "display.max_columns", 20)
    print(pd.DataFrame(rows).to_string(index=False))
    for risk in (0.5, 0.25):
        y = [account([v for v in t if v["in"] >= pd.Timestamp(f"{k}").timestamp() and v["in"] < pd.Timestamp(f"{k + 1}").timestamp()], risk, 0.25) for k in range(2022, 2027)]
        print(risk, "by calendar year, 25% rule:", [(k, v["state"], v["payouts"], round(v["paid"]), round(v.get("left", 0))) for k, v in zip(range(2022, 2027), y)])


if __name__ == "__main__":
    main()
