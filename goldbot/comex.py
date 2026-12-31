"""How well HistData's tick volume agrees with real COMEX gold futures volume. python -m goldbot.comex data/ticks GC.json (a Yahoo Finance chart answer for GC=F, 1h)"""
import json
import sys

import pandas as pd

from .volume import load_ticks, relative

if __name__ == "__main__":
    x = json.load(open(sys.argv[2]))["chart"]["result"][0]
    v = pd.Series(x["indicators"]["quote"][0]["volume"], index=pd.to_datetime(x["timestamp"], unit="s", utc=True), dtype=float).dropna()
    v.index = v.index.tz_convert("America/New_York").tz_localize(None) + pd.Timedelta(hours=7)
    ticks = load_ticks(sys.argv[1])
    v = v[(v > 0) & (v.index.minute == 0) & (v.index < ticks.index[-1])]
    a, b = relative(ticks, v.index, 3600), v / v.groupby(v.index.hour).transform(lambda x: x.rolling(20, min_periods=10).mean().shift())
    d = pd.DataFrame({"ticks": a.ticks, "futures": v, "rv": a.rv, "rv_futures": b}).dropna()
    print(len(d), "hours", d.index[0], d.index[-1])
    print("rank correlation: volume", round(d.ticks.rank().corr(d.futures.rank()), 2), "relative volume", round(d.rv.rank().corr(d.rv_futures.rank()), 2))
    high = d.rv > 1.5
    print("ticks high", high.sum(), "futures also high", round((d.rv_futures[high] > 1.5).mean(), 2), "| futures high at other hours", round((d.rv_futures[~high] > 1.5).mean(), 2))
