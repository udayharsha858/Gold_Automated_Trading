"""The 15m SL1 demo bot by itself at 0.5% risk: results, falls and one-phase prop accounts. python -m goldbot.sl1_alone"""
import numpy as np
import pandas as pd

from . import levels_filter as sl1, luxlayout as lux
from .accounts import days, path
from .confluence import results
from .data import load
from .points import load_m1
from .spread_stop import cheap

SINCE = ("2009", "2022", "2024", "2025", "2026")


def streak(r: pd.Series) -> int:
    lost = r <= 0
    return int(lost.groupby((~lost).cumsum()).sum().max())


def phase(low: np.ndarray, close: np.ndarray, i: int, floor: float, daily: float, goal: float = 0.08) -> tuple[str, int]:
    """An account opened on day i: does it reach the goal before a loss limit? Limits are checked against open losses too."""
    start = np.concatenate([[1.0], close[:-1]])
    base = start[i]
    lost = (low[i:] <= base * (1 - floor)) | (low[i:] <= start[i:] - daily * base)
    won = close[i:] >= base * (1 + goal)
    a, b = (int(v.argmax()) if v.any() else 10 ** 9 for v in (won, lost))
    return ("open", len(won)) if a == b else ("passed", a + 1) if a < b else ("failed", b + 1)


def main(risk: float = 0.5) -> None:
    m, bars = load_m1(), load()
    base = sl1.lines(lux.features(bars, 900), level=25)
    server = (bars.index.tz_convert("America/New_York").tz_localize(None) + pd.Timedelta(hours=7)).normalize()
    calendar = np.unique(server.as_unit("s").asi8 // 86400)
    when_day = pd.to_datetime(calendar, unit="D")
    month = when_day.to_period("M")
    starts = np.flatnonzero(np.r_[True, month[1:] != month[:-1]])
    pd.set_option("display.width", 250, "display.max_columns", 30)
    for cost, dollars, fees in (("bright", 0.48, 0.48), ("just", 0.34, 0.30), ("double", 0.48, 0.96)):
        x = sl1.simulate(m, cheap(base, "lux", 1.1 * base.R, dollars), "di", "tp2")
        x["r"], x["when"] = results(x, cost)[0], pd.to_datetime(x.entry_time, unit="s")
        x["entry_time"], x["exit_time"] = (pd.to_datetime(x[k], unit="s", utc=True) for k in ("entry_time", "exit_time"))
        p = path(bars, x, fees)
        rows = []
        for since in SINCE:
            y = x[x.when >= since]
            total = y.r.cumsum() * risk
            q = p[p.trade >= y.index[0]]
            low, close = days(q.assign(trade=q.trade - y.index[0]), y.r.to_numpy(), risk / 100, calendar)
            top = np.maximum.accumulate(np.concatenate([[1.0], close[:-1]]))
            rows.append({"since": since, "trades": len(y), "won_%": round((y.r > 0).mean() * 100, 1), "PF": round(y.r[y.r > 0].sum() / -y.r[y.r <= 0].sum(), 3),
                         "t": round(y.r.mean() / y.r.std() * len(y) ** .5, 2), "total_%": round(total.iloc[-1], 1), "fall_%": round((np.maximum(total.cummax(), 0) - total).max(), 1),
                         "fall with open losses_%": round((1 - low / top).max() * 100, 1), "avg win_%": round(y.r[y.r > 0].mean() * risk, 2), "avg loss_%": round(y.r[y.r <= 0].mean() * risk, 2),
                         "losing streak": streak(y.r), "worst day_%": round((y.groupby("day").r.sum() * risk).min(), 2), "held h": round(y.held.median() / 3600, 1)})
        print(cost, "\n", pd.DataFrame(rows).to_string(index=False))
        if cost != "bright":
            continue
        g = x.r.mul(risk).groupby(x.when.dt.year)
        year = pd.DataFrame({"trades": g.size(), "total_%": g.sum().round(1), "fall_%": g.apply(lambda v: (np.maximum(v.cumsum().cummax(), 0) - v.cumsum()).max()).round(1)})
        print(year.T.to_string())
        by = x[x.when >= "2026"]
        print((by.r * risk).groupby(by.when.dt.month).agg(["size", "sum"]).round(1).T.to_string())
        curve = x[x.when >= "2022"].r.cumsum() * risk
        gap = (np.maximum(curve.cummax(), 0) - curve)
        worst = gap.idxmax()
        print("deepest since 2022: from", x.when[curve.loc[:worst].idxmax()], "to", x.when[worst], "| back at the top:", x.when[gap.loc[worst:][gap.loc[worst:] <= 1e-9].index].min())
        monthly = (x[x.when >= "2024"].r * risk).groupby(x.when.dt.to_period("M")).sum()
        print("months since 2024:", len(monthly), "up:", (monthly > 0).sum(), "worst:", round(monthly.min(), 1), "best:", round(monthly.max(), 1))
        for size in (0.25, 0.5):
            low, close = days(p, x.r.to_numpy(), size / 100, calendar)
            for name, floor, daily in (("firm limits 8% / 4%", 0.08, 0.04), ("bot stops at 6% / 3%", 0.06, 0.03)):
                for since in ("2009-08", "2022", "2024"):
                    got = pd.DataFrame([phase(low, close, i, floor, daily) for i in starts if when_day[i] >= pd.Timestamp(since)], columns=["end", "days"])
                    print(size, name, since, len(got), got.end.value_counts().to_dict(), "median trading days", got.groupby("end").days.median().to_dict())


if __name__ == "__main__":
    main()
