"""The demo bots' days under a prop firm's consistency rule. python -m goldbot.consistency

Rule: the best day may make at most X% of the total profit. The bots close the day at X% of the profit target. Trades as in goldbot/news_pause.py (news pause on, half the risk against the trend).
A trade's whole result counts on the day it closes, counted from 1:00 on the New York + 7 h clock. One challenge starts each month; it ends at the target or at -8%."""
import numpy as np
import pandas as pd

from . import levels_filter as sl1, luxlayout as lux
from .data import load
from .news_pause import exact, money, pauses
from .one_trade import together
from .points import load_m1
from .spread_stop import cheap

TARGET, LIMIT, SHARES = 8.0, 8.0, (50, 40, 30, 25, 20, 15)


def capped(x: pd.DataFrame, cap: float) -> pd.DataFrame:
    """Results in % with the day closed at `cap`: the trade that gets there closes there, and no trade opens for the rest of that day."""
    done, total, shut, out = None, 0.0, {}, []
    for opened, day, closed, r in zip(x.t, x.day, x.closed, x.pct):
        if day != done:
            done, total = day, 0.0
        if any(a <= opened < b for a, b in shut.items()):
            out.append(np.nan)                                        # never opened
            continue
        out.append(min(r, max(cap - total, 0.0)) if r > 0 else r)
        total += out[-1]
        if total >= cap - 1e-9:
            shut = {closed: (day + 1) * 86400 + 3600}
    return x.assign(pct=out).dropna(subset="pct")


def challenges(x: pd.DataFrame, share: float) -> dict:
    """Challenges that reach the target, and those where the best day is then within `share` % of the total."""
    when, passed, lost, fine = pd.to_datetime(x.closed, unit="s"), 0, 0, 0
    for start in pd.date_range("2022-01-01", "2026-10-01", freq="MS"):
        y = x[when >= start]
        total, days = 0.0, {}
        for day, r in zip(y.day, y.pct):
            total += r
            days[day] = days.get(day, 0.0) + r
            if total <= -LIMIT or total >= TARGET - 1e-9:
                lost, passed = lost + (total < 0), passed + (total > 0)
                fine += total > 0 and max(days.values()) <= share / 100 * total + 1e-6
                break
    return {"reached +8%": passed, "broke -8%": lost, "best day within the rule": fine}


def main() -> None:
    m, bars = load_m1(), load()
    d5, d15 = lux.features(bars, 300), sl1.lines(lux.features(bars, 900), level=25)
    d5, d15 = cheap(d5, "dip", d5.R), cheap(d15, "lux", 1.1 * d15.R)
    x = money(m, d15, *together(m, d5, d15, pause=pauses(m["t"], exact())))
    x["closed"] = m["t"][np.searchsorted(m["utc"], x.exit_time)]
    x["day"] = (x.closed - 3600) // 86400
    x = x[x.t >= pd.Timestamp("2022").timestamp()].reset_index(drop=True)
    rows = []
    for share in (None, *SHARES):
        for cap in ([3.0] if share is None else [3.0, min(3.0, TARGET * share / 100)]):
            y = capped(x, cap)
            total, lost = y.pct.cumsum(), y.pct <= 0
            rows.append({"rule": f"{share}%" if share else "none", "day closes at_%": round(cap, 2), "trades": len(y), "total_%": round(y.pct.sum(), 1),
                         "deepest fall_%": round((np.maximum(total.cummax(), 0) - total).max(), 1), "losses in a row": int(lost.groupby((~lost).cumsum()).sum().max()),
                         "days closed early": int((y.groupby("day").pct.sum() >= cap - 1e-9).sum()), **challenges(y, share or 100)})
    pd.set_option("display.width", 220, "display.max_columns", 20)
    print(pd.DataFrame(rows).to_string(index=False))


if __name__ == "__main__":
    main()
