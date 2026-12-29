"""Build 5-minute XAUUSD bars from HistData 1-minute zips.

Download the "ASCII / 1-minute bar" zips for XAUUSD by hand from histdata.com into
data/raw, then run: python -m goldbot.data
"""
import io
import zipfile
from pathlib import Path

import pandas as pd

RAW = Path("data/raw")
BARS = Path("data/xauusd_m5.csv.gz")


def decode(text: bytes) -> pd.DataFrame:
    df = pd.read_csv(io.BytesIO(text), sep=";", header=None,
                     names=["time", "open", "high", "low", "close", "volume"])
    # HistData documents fixed UTC-5, but these XAUUSD files are London clock time minus 5 hours:
    # the daily 17:00 New York close sits at 17:00 in summer and winter, and moves to 16:00
    # only in the weeks when London and New York change their clocks on different dates.
    london = pd.to_datetime(df.pop("time"), format="%Y%m%d %H%M%S") + pd.Timedelta(hours=5)
    df.index = pd.DatetimeIndex(london).tz_localize("Europe/London", ambiguous="NaT", nonexistent="NaT").tz_convert("UTC")
    df = df[df.index.notna()]   # clock-change hour, always a closed Sunday
    return df[["open", "high", "low", "close"]]


def to_m5(m1: pd.DataFrame) -> pd.DataFrame:
    m1 = m1[~m1.index.duplicated()].sort_index()
    return m1.resample("5min").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna()


def main() -> None:
    frames = []
    for path in sorted(RAW.glob("*.zip")):
        with zipfile.ZipFile(path) as z:
            frames += [decode(z.read(n)) for n in z.namelist() if n.endswith(".csv")]
    m5 = to_m5(pd.concat(frames))
    m5.to_csv(BARS)
    print(f"{len(m5)} bars, {m5.index[0]} to {m5.index[-1]}, price {m5.low.min()} to {m5.high.max()}")


def load(path=BARS) -> pd.DataFrame:
    df = pd.read_csv(path, index_col=0, parse_dates=True)
    df.index = pd.to_datetime(df.index, utc=True)
    return df


if __name__ == "__main__":
    main()
