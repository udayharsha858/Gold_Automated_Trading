"""Download 1-minute XAUUSD bid candles from Dukascopy and cache 5-minute bars.

python -m goldbot.data 2021-01-01 2026-12-24
"""
import lzma
import struct
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

URL = "https://datafeed.dukascopy.com/datafeed/XAUUSD/{y}/{m:02d}/{d:02d}/BID_candles_min_1.bi5"
RAW = Path("data/raw")
BARS = Path("data/xauusd_m5.csv.gz")
RECORD = struct.Struct(">5if")   # seconds, open, close, low, high, volume
SCALE = 1000.0


def decode(raw: bytes, day: pd.Timestamp) -> pd.DataFrame:
    rows = [(day + pd.Timedelta(seconds=t), o / SCALE, h / SCALE, l / SCALE, c / SCALE, v)
            for t, o, c, l, h, v in RECORD.iter_unpack(lzma.decompress(raw))] if raw else []
    df = pd.DataFrame(rows, columns=["time", "open", "high", "low", "close", "volume"]).set_index("time")
    return df[df.volume > 0]   # zero volume means the market was closed


def fetch(day: pd.Timestamp) -> bytes:
    path = RAW / f"{day:%Y-%m-%d}.bi5"
    if path.exists():
        return path.read_bytes()
    url = URL.format(y=day.year, m=day.month - 1, d=day.day)   # their months start at 0
    for attempt in range(5):
        try:
            with urllib.request.urlopen(url, timeout=30) as r:
                raw = r.read()
            break
        except urllib.error.HTTPError as e:
            if e.code == 404:
                raw = b""
                break
            if e.code == 403 or attempt == 4:
                raise
        except (urllib.error.URLError, TimeoutError):
            if attempt == 4:
                raise
        time.sleep(2 ** attempt)
    path.write_bytes(raw)
    return raw


def main(start: str, end: str) -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    days = [d for d in pd.date_range(start, end, tz="UTC") if d.weekday() != 5]
    with ThreadPoolExecutor(4) as pool:
        frames = [decode(raw, d) for d, raw in zip(days, pool.map(fetch, days))]
    m1 = pd.concat([f for f in frames if len(f)])
    m5 = m1.resample("5min").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna()
    m5.to_csv(BARS)
    print(f"{len(m5)} bars, {m5.index[0]} to {m5.index[-1]}, price {m5.low.min()} to {m5.high.max()}")


def load(path=BARS) -> pd.DataFrame:
    df = pd.read_csv(path, index_col=0, parse_dates=True)
    df.index = pd.to_datetime(df.index, utc=True)
    return df


if __name__ == "__main__":
    main(*sys.argv[1:3])
