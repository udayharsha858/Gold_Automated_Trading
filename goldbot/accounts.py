"""The two chosen rules at two accounts' costs, and how often they would break prop account loss limits.

python -m goldbot.accounts. No rule is changed here. The limits come from review sites and are not confirmed.
"""
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from .config import CostConfig, RiskConfig
from .data import load
from .points import load_m1
from .scalp_v2 import CHARTS, prepare, simulate
from .trend import run_trend

SLIP = 0.10
# spread plus commission, dollars per ounce
ACCOUNTS = {"BrightFunded": 0.20, "BrightFunded + commission": 0.20 + 0.08, "JustMarkets + commission": 0.04 + 0.06, "our usual": 0.30}
# Shares of the starting size: daily loss, total loss, and whether the total trails the highest equity (until it reaches the start)
LIMITS = {"1-Step (3% day, 6% trailing)": (0.03, 0.06, True), "2-Step Bright (4% day, 8%)": (0.04, 0.08, False),
          "2-Step Classic (5% day, 10%)": (0.05, 0.10, False)}
PERIODS = {"2009-2018": ("2009-08-01", "2019-01-01"), "2019-2026": ("2019-01-01", "2027-01-01"), "2024-2026": ("2024-01-01", "2027-01-01"),
           "all": ("2009-08-01", "2027-01-01")}
YEAR = 252


def trades(rule: str, spread: float) -> pd.DataFrame:
    """entry_time, exit_time (UTC), side, entry, exit, R (stop distance) and r: result in units of the full planned loss."""
    fees = spread + 2 * SLIP
    if rule == "4h":
        x, _, _ = run_trend(load(), risk=RiskConfig(daily_profit_cap=0.03), costs=CostConfig(spread, SLIP), trade_from="2009-08-01", timeframe="4h")
        x = x.rename(columns={"risk": "R"})
        x["r"] = x.r * x.R / (x.R + fees)
    else:
        x = simulate(load_m1(), prepare(load(), CHARTS[rule]), "day_break", "plain", CHARTS[rule], spread)
        x["entry_time"], x["exit_time"] = (pd.to_datetime(x[k], unit="s", utc=True) for k in ("entry_time", "exit_time"))
        x = x[x.entry_time >= "2009-08-01"].reset_index(drop=True)
        paid = spread + SLIP * (1 + (~x.limit_out.astype(bool)).astype(int))
        x["r"] = ((x.exit - x.entry) * x.side - paid) / (x.R + fees)
    return x


def path(bars: pd.DataFrame, x: pd.DataFrame, fees: float) -> pd.DataFrame:
    """For each 5-minute bar with an open trade: trade number, worst and closing open result in R, and the day."""
    t = bars.index.as_unit("s").asi8
    server = (bars.index.tz_convert("America/New_York").tz_localize(None) + pd.Timedelta(hours=7)).as_unit("s").asi8 // 86400
    lo, hi, cl = (bars[k].to_numpy() for k in ("low", "high", "close"))
    a = np.searchsorted(t, x.entry_time.dt.as_unit("s").astype("int64"), side="right") - 1
    b = np.searchsorted(t, x.exit_time.dt.as_unit("s").astype("int64"), side="right") - 1
    parts = []
    for k, (i, j, s, e, R, r) in enumerate(zip(a, b, x.side, x.entry, x.R, x.r)):
        worst = ((lo if s == 1 else hi)[i:j + 1] - e) * s
        full = R + fees
        w, c = (worst - fees) / full, ((cl[i:j + 1] - e) * s - fees) / full
        w[0] = min(max(w[0], -1.0), 0.0)                       # that bar may have started before the entry
        w[-1], c[-1] = min(r, w[-2] if len(w) > 1 else 0.0), r      # and the last one goes on after the exit
        parts.append(pd.DataFrame({"trade": k, "worst": w, "close": c, "day": server[i:j + 1]}))
    return pd.concat(parts, ignore_index=True)


def days(p: pd.DataFrame, r: np.ndarray, risk, calendar: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Lowest and closing equity of each day, starting from 1."""
    risk = np.broadcast_to(risk, len(r))
    each = risk[p.trade]
    before = np.concatenate([[1.0], np.cumprod(1 + risk * r)])[p.trade]
    g = pd.DataFrame({"day": p.day, "low": before * (1 + each * p.worst), "close": before * (1 + each * p.close)}).groupby("day")
    close = g.close.last().reindex(calendar).ffill().fillna(1.0).to_numpy()
    low = g.low.min().reindex(calendar).to_numpy()
    start = np.concatenate([[1.0], close[:-1]])
    return np.fmin(np.fmin(low, close), start), close


def breaches(low: np.ndarray, close: np.ndarray, starts: np.ndarray, daily: float, total: float, trailing: bool, length: int = YEAR) -> np.ndarray:
    """For an account opened on each start day: 0 fine for `length` days, 1 daily limit, 2 total limit."""
    start = np.concatenate([[1.0], close[:-1]])
    out = []
    for i in starts:
        e0, l, s = start[i], low[i:i + length], start[i:i + length]
        top = np.maximum.accumulate(s) if trailing else e0
        floor = np.minimum(top - total * e0, e0) if trailing else e0 * (1 - total)
        a, b = l <= s - daily * e0, l <= floor
        fa, fb = (int(k.argmax()) if k.any() else 10 ** 9 for k in (a, b))
        out.append(0 if fa == fb == 10 ** 9 else 1 if fa <= fb else 2)
    return np.array(out)


def with_lots(x: pd.DataFrame, fees: float, equity: float, risk: float, force: bool) -> tuple[np.ndarray, np.ndarray]:
    """Share of equity really risked on each trade with whole 0.01 lots (1 ounce), and the lots in ounces.

    force: take 0.01 lot even when it risks more than planned; otherwise skip the trade."""
    share, size = np.zeros(len(x)), np.zeros(len(x))
    for k, (R, r) in enumerate(zip(x.R.to_numpy() + fees, x.r.to_numpy())):
        if equity <= 0:
            break
        size[k] = max(np.floor(equity * risk / R + 1e-9), 1 if force else 0)
        share[k] = size[k] * R / equity
        equity += size[k] * R * r
    return share, size


def real_accounts(rule: str, x: pd.DataFrame, p: pd.DataFrame, fees: float, equity: float, risks, force: bool, starts, calendar) -> list:
    """The same one-year accounts, one opened each month, with real lot sizes. Limits: 2-Step Bright."""
    first = pd.to_datetime(calendar, unit="D")
    entry = (x.entry_time.dt.tz_convert("America/New_York").dt.tz_localize(None) + pd.Timedelta(hours=7)).dt.normalize().to_numpy()
    rows = []
    for risk in risks:
        got = []
        for i in starts:
            cal = calendar[i:i + YEAR]
            use = np.flatnonzero((entry >= first[i]) & (entry <= first[i + YEAR - 1]))
            if not len(use):
                continue
            y = x.iloc[use]
            q = p[p.trade.between(use[0], use[-1])]
            q = q.assign(trade=q.trade - use[0])
            share, size = with_lots(y, fees, equity, risk, force)
            low, close = days(q, y.r.to_numpy(), share, cal)
            broken = breaches(low, close, np.array([0]), 0.04, 0.08, False)[0]
            got.append((first[i], broken, low.min(), close[-1], share[share > 0].mean() if share.any() else 0, share.max(), (size == 0).mean(), size.mean()))
        g = pd.DataFrame(got, columns=["start", "broken", "lowest", "end", "avg_risk", "max_risk", "skipped", "ounces"])
        for name, h in (("all", g), ("since 2024", g[g.start >= "2024-01-01"])):
            rows.append({"rule": rule, "equity": equity, "risk": risk * 100, "started": name, "accounts": len(h), "broke_2step_%": round((h.broken > 0).mean() * 100),
                         "lost_half_%": round((h.lowest <= 0.5).mean() * 100), "emptied_%": round((h.lowest <= 0).mean() * 100),
                         "median_year_%": round((h.end.median() - 1) * 100, 1), "worst_year_%": round((h.end.min() - 1) * 100, 1), "best_year_%": round((h.end.max() - 1) * 100, 1),
                         "deepest_%": round((1 - h.lowest.min()) * 100, 1),
                         "avg_real_risk_%": round(h.avg_risk.mean() * 100, 2), "max_real_risk_%": round(h.max_risk.max() * 100, 1),
                         "skipped_%": round(h.skipped.mean() * 100), "avg_lot": round(h.ounces.mean() / 100, 3)})
    return rows


def test(rule: str) -> tuple[list, list, list]:
    bars, costs, limits, real = load(), [], [], []
    server = (bars.index.tz_convert("America/New_York").tz_localize(None) + pd.Timedelta(hours=7)).normalize()
    calendar = np.unique(server[bars.index >= "2009-08-01"].as_unit("s").asi8 // 86400)
    when = pd.to_datetime(calendar, unit="D")
    month = when.to_period("M")
    starts = np.flatnonzero(np.r_[True, month[1:] != month[:-1]])
    starts = starts[starts + YEAR <= len(calendar)]
    for account, spread in ACCOUNTS.items():
        x = trades(rule, spread)
        p = path(bars, x, spread + 2 * SLIP)
        for period, (a, b) in PERIODS.items():
            y = x[(x.entry_time >= a) & (x.entry_time < b)]
            eq = np.concatenate([[1.0], np.cumprod(1 + 0.005 * y.r)])
            low = np.concatenate([[1.0], np.cumprod(1 + 0.0025 * y.r)])
            costs.append({"rule": rule, "account": account, "period": period, "trades": len(y), "win": round((y.r > 0).mean() * 100, 1),
                          "pf": round(y.r[y.r > 0].sum() / -y.r[y.r < 0].sum(), 2), "t": round(y.r.mean() / y.r.std() * len(y) ** 0.5, 2),
                          "return": round((eq[-1] - 1) * 100, 1), "max_dd": round((1 - eq / np.maximum.accumulate(eq)).max() * 100, 1),
                          "return_0.25": round((low[-1] - 1) * 100, 1), "max_dd_0.25": round((1 - low / np.maximum.accumulate(low)).max() * 100, 1)})
        if account.endswith("commission"):
            mine = (50000, (0.0025, 0.005), False) if account.startswith("Bright") else (500, (0.005,), True)
            fees = spread + 2 * SLIP
            real += [{"stops": "as they were", **k} for k in real_accounts(rule, x, p, fees, *mine, starts, calendar)]
            # Gold was far cheaper before, so also: the same wins and losses with every stop as wide as in 2026
            wide = x.assign(R=x.R[x.entry_time >= "2026-01-01"].mean())
            real += [{"stops": f"all ${wide.R.iloc[0]:.0f}", **k} for k in real_accounts(rule, wide, p, fees, *mine, starts, calendar)]
        if not account.startswith("BrightFunded"):
            continue
        for name, (daily, total, trailing) in LIMITS.items():
            def share(risk, first=0):
                low, close = days(p, x.r.to_numpy(), risk, calendar)
                return breaches(low, close, starts[starts >= first], daily, total, trailing)
            now, quarter = share(0.005), share(0.0025)
            recent = share(0.005, int(np.searchsorted(when, pd.Timestamp("2024-01-01"))))
            grid = np.arange(0.0005, 0.0101, 0.0005)
            hit = np.array([(share(f) > 0).mean() for f in grid])
            def largest(ok):
                bad = np.flatnonzero(~ok)
                return round(100 * grid[(bad[0] if len(bad) else len(grid)) - 1], 2) if ok[0] else 0
            limits.append({"rule": rule, "account": account, "limit": name, "accounts": len(now), "broken_%": round((now > 0).mean() * 100),
                           "by_day_limit_%": round((now == 1).mean() * 100), "broken_at_0.25_%": round((quarter > 0).mean() * 100), "broken_since_2024_%": round((recent > 0).mean() * 100),
                           "risk_never_broken": largest(hit == 0), "risk_1_in_20": largest(hit <= 0.05)})
    return costs, limits, real


def main() -> None:
    load_m1()
    with ProcessPoolExecutor(3) as pool:
        done = list(pool.map(test, ("5m", "15m", "4h")))
    pd.set_option("display.width", 250, "display.max_columns", 30)
    for i, name in enumerate(("costs", "limits", "real")):
        table = pd.DataFrame(sum((d[i] for d in done), []))
        table.to_csv(f"results/accounts_{name}.csv", index=False)
        print(table.to_string(index=False), "\n")


if __name__ == "__main__":
    main()
