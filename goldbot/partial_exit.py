"""Test the exits in docs/partial_exit_test_plan.md. python -m goldbot.partial_exit"""
import numpy as np
import pandas as pd

from . import levels_filter as sl1, luxlayout as lux
from .confluence import COSTS, COVER, HOLD
from .data import load
from .levels import NONE, STOP, first, setups
from .points import load_m1
from .spread_stop import cheap

VERSIONS = [("now", None)] + [(rest, at) for at in ("halfway", "TP1") for rest in ("breakeven", "half, TP2", "half, trail")]
SPANS = {"2009-2021": ("2009", "2022"), "2022-2026": ("2022", "2027"), "2026": ("2026", "2027"), "2009-2026": ("2009", "2027")}
EVEN = 0.1


def after_trigger(m: dict, s: int, p: float, R: float, goal: float | None, g: int, last: int, trail: bool) -> tuple[int, float, bool]:
    """Exit minute, price and whether it was a limit order, for what is left after the trigger in minute g."""
    good, bad = (m["high"], m["low"]) if s == 1 else (m["low"], m["high"])
    stop = np.full(last - g, p + s * COVER)                                     # for the minutes g + 1 to last
    if trail:
        best = np.maximum.accumulate((good[g:last] - p) * s)                    # best price up to the minute before
        stop = p + s * np.maximum(COVER, best - R)
    lost = first((bad[g + 1:last + 1] - stop) * s <= 0)
    won = first((good[g:last + 1] - goal) * s >= 0) if goal is not None else NONE
    if won < NONE and won <= lost:                                              # won counts from g, lost from g + 1
        return g + won, goal, True
    if lost < NONE:
        x = g + 1 + lost
        return x, (min if s == 1 else max)(m["open"][x], stop[lost]), False
    return last, m["close"][last], False


def simulate(m: dict, d: pd.DataFrame, rest: str, trigger: str | None) -> pd.DataFrame:
    a, way, free, rows = sl1.arrays(d), d.way.to_numpy(), 0, []
    spread, slip = COSTS["bright"]
    for i, s, j, last in setups(m, d, "lux", True):
        if j < free:
            continue
        free, row = sl1.one(m, a, i, s, j, last, "di", "tp2")
        if not row:
            continue
        at, x = (int(np.searchsorted(m["utc"], v)) for v in row[:2])
        p, R, e, D = row[4], row[6], a["close"][i], a["R"][i]
        parts = [(row[5], row[7])]
        if trigger:
            level = (p + e + 2 * s * D) / 2 if trigger == "halfway" else e + s * D
            begin = max(at + 1, int(np.searchsorted(m["t"], m["t"][at] + HOLD)))
            g = first(((m["high"] if s == 1 else m["low"])[begin:x + 1] - level) * s >= 0) + begin
            if g < x or g == x and row[9] == "TP2":                             # a stop in the same minute comes first
                x, price, limit = after_trigger(m, s, p, R, None if "trail" in rest else e + 2 * s * D, g, last, "trail" in rest)
                parts = [(price, limit)] if rest == "breakeven" else [(level, True), (price, limit)]
                free = x + 1
        full = R + spread + 2 * slip
        r = np.mean([((v - p) * s - spread - slip * (1 + (not limit))) / full for v, limit in parts])
        k = np.searchsorted(a["end"], m["t"][at], side="right") - 1
        rows.append((row[0], m["utc"][x], s, r, way[k] * s, i))
    x = pd.DataFrame(rows, columns=["entry_time", "exit_time", "side", "r", "trend", "signal"])
    return x.assign(when=pd.to_datetime(x.entry_time, unit="s"))


def longest(bad: np.ndarray) -> int:
    run = best = 0
    for v in bad:
        run = run + 1 if v else 0
        best = max(best, run)
    return best


def summary(r: pd.Series, risk: float = 0.5) -> dict:
    total = r.cumsum() * risk
    return {"trades": len(r), "win_%": round((r > EVEN).mean() * 100), "near zero_%": round((r.abs() <= EVEN).mean() * 100), "loss_%": round((r < -EVEN).mean() * 100),
            "avg win": round(r[r > EVEN].mean(), 2), "PF": round(r[r > 0].sum() / -r[r <= 0].sum(), 2), "total_%": round(r.sum() * risk, 1),
            "fall_%": round((np.maximum(total.cummax(), 0) - total).max(), 1), "losses in a row": longest(r < -EVEN), "no real win in a row": longest(r <= EVEN)}


def main() -> None:
    m, d = load_m1(), sl1.lines(lux.features(load(), 900), level=25)
    d = cheap(d, "lux", (STOP - 1) * d.R)
    rows, pairs, groups, now = [], [], [], None
    for rest, trigger in VERSIONS:
        x = simulate(m, d, rest, trigger)
        now = x if now is None else now
        same = now.merge(x, on="signal", suffixes=("", "_new"))
        for span, (a, b) in SPANS.items():
            key = {"version": rest, "trigger": trigger, "span": span}
            y = x[(x.when >= a) & (x.when < b)]
            rows.append({**key, **summary(y.r)})
            z = same[(same.when >= a) & (same.when < b)]
            gain = z.r_new - z.r
            if trigger:
                pairs.append({**key, "same entries": len(z), "difference in R": round(gain.mean(), 3), "t": round(gain.mean() / gain.std() * len(z) ** 0.5, 2),
                              "losses saved": int(((z.r < -EVEN) & (z.r_new >= -EVEN)).sum()), "TP2 wins cut": int(((z.r > EVEN) & (z.r_new < z.r - EVEN)).sum())})
            for g, name in ((1, "with"), (-1, "against"), (0, "unclear")):
                if (y.trend == g).sum() > 5:
                    groups.append({**key, "30m+1h trend": name, **summary(y.r[y.trend == g])})
    pd.set_option("display.width", 250, "display.max_columns", 40, "display.max_rows", 500)
    for name, v in (("VERSIONS", rows), ("AGAINST NOW", pairs), ("TREND", groups)):
        print(f"\n{name}\n{pd.DataFrame(v).to_string(index=False)}")


if __name__ == "__main__":
    main()
