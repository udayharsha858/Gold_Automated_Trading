"""The SL1 bot without trades against the 30m and 1h trend. python -m goldbot.no_against"""
import numpy as np
import pandas as pd

from . import levels_filter as sl1, luxlayout as lux
from .confluence import results
from .data import load
from .one_trade import together
from .points import load_m1
from .spread_stop import cheap

VERSIONS = ("now", "at the signal", "while it waits", "both")
SPANS = {"2009-2021": ("2009", "2021"), "2022-2026": ("2022", "2026"), "2026": ("2026", "2026")}


def without(d: pd.DataFrame, version: str) -> pd.DataFrame:
    """At the signal: a signal against the trend is dropped. While it waits: the order is there only while the trend is not against it."""
    if version in ("at the signal", "both"):
        d = d.assign(lux=np.where(d.way == -d.lux, 0, d.lux))
    return d.assign(trend=d.way) if version in ("while it waits", "both") else d


def rate(x: pd.DataFrame, risk: float = 0.5) -> list:
    out = []
    x = x.sort_values("exit_time")
    x = pd.Series(results(x, "bright")[0], index=pd.to_datetime(x.entry_time, unit="s"))
    for span, (a, b) in SPANS.items():
        r = x[(x.index.year >= int(a)) & (x.index.year <= int(b))]
        total, lost = (r * risk).cumsum(), r <= 0
        out.append({"span": span, "trades": len(r), "won_%": round((~lost).mean() * 100), "PF": round(r[r > 0].sum() / -r[lost].sum(), 2), "total_%": round(r.sum() * risk, 1),
                    "deepest fall_%": round((np.maximum(total.cummax(), 0) - total).max(), 1), "losses in a row": int(lost.groupby((~lost).cumsum()).sum().max()),
                    "t": round(r.mean() / r.std() * len(r) ** 0.5, 2)})
    return out


def main() -> None:
    m, bars = load_m1(), load()
    d5, d15 = lux.features(bars, 300), sl1.lines(lux.features(bars, 900), level=25)
    d5, d15 = cheap(d5, "dip", d5.R), cheap(d15, "lux", 1.1 * d15.R)
    rows = []
    for v in VERSIONS:
        d = without(d15, v)
        for bots, x in (("SL1 alone", sl1.simulate(m, d, "di", "tp2")), ("both bots", pd.concat(together(m, d5, d)))):
            rows += [{"bots": bots, "version": v, **r} for r in rate(x)]
    pd.set_option("display.width", 200, "display.max_columns", 20)
    print(pd.DataFrame(rows).sort_values(["bots", "span"], kind="stable").to_string(index=False))


if __name__ == "__main__":
    main()
