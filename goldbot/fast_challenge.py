"""How often a new prop account reaches +8% within one or three months with both demo bots. python -m goldbot.fast_challenge

Follows open trades on 5-minute bars. "firm": only the firm's limits (4% a day, 8% in total). "bot": also the bots' own stops
(3% and 6%, no trade that could cross them) and the 3% daily profit cap. The goal counts closed profit only."""
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from . import levels_filter as sl1, luxlayout as lux
from .confluence import results
from .data import load
from .one_trade import together
from .points import load_m1
from .spread_stop import cheap

RISKS, MONTH, QUARTER, FEES = (0.005, 0.01, 0.015, 0.02), 21, 63, 0.48


def prepare() -> tuple[list, np.ndarray]:
    m, bars = load_m1(), load()
    d5, d15 = lux.features(bars, 300), sl1.lines(lux.features(bars, 900), level=25)
    x = pd.concat(together(m, cheap(d5, "dip", d5.R), cheap(d15, "lux", 1.1 * d15.R))).sort_values("entry_time").reset_index(drop=True)
    x["r"] = results(x, "bright")[0]
    x = x[x.entry_time >= pd.Timestamp("2022-01-01").timestamp()].reset_index(drop=True)
    t = bars.index.as_unit("s").asi8
    clock = bars.index.tz_convert("America/New_York").tz_localize(None) + pd.Timedelta(hours=6)       # the firm's day starts at 1:00 broker time
    day = clock.as_unit("s").asi8 // 86400
    calendar = np.unique(day[bars.index >= "2022-01-01"])
    lo, hi, cl = (bars[k].to_numpy() for k in ("low", "high", "close"))
    rows = []
    for k, y in enumerate(x.itertuples()):
        i, j = (int(np.searchsorted(t, v, side="right")) - 1 for v in (y.entry_time, y.exit_time))
        full, s = y.R + FEES, y.side
        a, b = (lo, hi) if s == 1 else (hi, lo)
        worst, best, close = (((v[i:j + 1] - y.entry) * s - FEES) / full for v in (a, b, cl))
        worst[0], best[0] = np.clip(worst[0], -1, 0), min(best[0], close[0])      # that bar may have started before the entry
        worst[-1], best[-1], close[-1] = min(y.r, worst[-2] if j > i else 0), y.r, y.r
        for n in range(j - i + 1):
            rows.append((i + n, k, int(np.searchsorted(calendar, day[i + n])), float(worst[n]), float(best[n]), float(close[n]), n == 0, n == j - i))
    rows.sort()
    return rows, calendar


def account(rows: list, start: int, risk: float, bot: bool, goal: float = 0.08) -> tuple[str, int]:
    """Outcome and the trading day it came on (1 is the first)."""
    balance, live, today, top, begun = 1.0, {}, start, 1.0, 1.0
    day_stop, total_stop = (0.03, 0.06) if bot else (0.04, 0.08)
    for _, k, day, worst, best, close, first, last in rows:
        if day >= start + QUARTER:
            break
        if day != today:
            today, top = day, max(balance, balance + sum(v[1] for v in live.values()))
            begun = balance + sum(v[1] for v in live.values())
        floor = max(top - day_stop, 1 - total_stop)
        if first:
            size = balance * risk
            if bot and (balance >= begun * 1.03 * 0.9995 or balance - size - sum(v[0] for v in live.values()) < floor):
                if not live and balance - size < 1 - total_stop:
                    return "stopped", day - start + 1                             # too close to the total stop: the bot never trades again
                continue
            live[k] = [size, 0.0]
        if k not in live:
            continue
        size = live[k][0]
        others = sum(v[1] for n, v in live.items() if n != k)
        if balance + others + size * worst <= floor:
            if not bot:
                return "failed", day - start + 1
            balance, live = floor, {}                                             # the bot closes everything there
            continue
        cap = begun * 1.03 - balance
        if bot and size * best >= cap:
            balance += cap
            del live[k]
        elif last:
            balance += size * close
            del live[k]
        else:
            live[k][1] = size * close
        if balance >= 1 + goal:
            return "passed", day - start + 1
    return "open", QUARTER


def run(job: tuple) -> list:
    risk, bot = job
    rows, calendar = prepare()
    day = np.array([r[2] for r in rows])
    out = []
    for i in range(0, len(calendar) - MONTH, 5):                                  # a new account every fifth trading day
        a, b = np.searchsorted(day, (i, i + QUARTER))
        new = next((r[1] for r in rows[a:] if r[6]), 10 ** 9)                     # leave out trades opened before the account
        end, days = account([r for r in rows[a:b] if r[1] >= new], i, risk, bot)
        out.append((risk * 100, "bot" if bot else "firm", pd.Timestamp(calendar[i] * 86400, unit="s"), i + QUARTER <= len(calendar), end, days))
    return out


def main() -> None:
    with ProcessPoolExecutor(4) as pool:
        x = pd.DataFrame(sum(pool.map(run, [(r, b) for b in (False, True) for r in RISKS]), []), columns=["risk_%", "limits", "start", "whole", "end", "days"])
    rows = []
    for name, y in (("2022-2026", x), ("2022-2023", x[x.start < "2024"]), ("2024-2025", x[(x.start >= "2024") & (x.start < "2026")]), ("2026", x[x.start >= "2026"])):
        for (limits, risk), g in y.groupby(["limits", "risk_%"]):
            row = {"started": name, "limits": limits, "risk_%": risk, "accounts": len(g)}
            for days, label, h in ((MONTH, "1m", g), (QUARTER, "3m", g[g.whole])):
                done = h.days <= days
                row |= {f"{label} +8%": round((done & (h.end == "passed")).mean() * 100), f"{label} limit": round((done & h.end.isin(["failed", "stopped"])).mean() * 100)}
            rows.append(row | {"3m accounts": int(g.whole.sum())})
    pd.set_option("display.width", 200)
    print(pd.DataFrame(rows).to_string(index=False))


if __name__ == "__main__":
    main()
