"""Count the quotes per minute of one HistData tick zip. python -m goldbot.ticks in.zip data/ticks/c_2026_1.csv"""
import sys
import zipfile

import pandas as pd
src, out = sys.argv[1:]
with zipfile.ZipFile(src) as z:
    n = [x for x in z.namelist() if x.endswith(".csv")]
    parts = []
    for x in n:
        for c in pd.read_csv(z.open(x), header=None, usecols=[0, 1, 2], names=["t", "b", "a"], dtype={"t": str}, chunksize=2_000_000):
            c["m"] = c.t.str[:13]
            c["spread"] = c.a - c.b
            c["moved"] = (c.b.diff().fillna(1) != 0)
            parts.append(c.groupby("m").agg(ticks=("b", "size"), moved=("moved", "sum"), spread=("spread", "sum")))
d = pd.concat(parts).groupby(level=0).sum()
d["spread"] /= d.ticks
d.to_csv(out)
