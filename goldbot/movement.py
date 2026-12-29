"""Test the exit in docs/movement_test_plan.md. python -m goldbot.movement [results.csv]"""
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from .data import load
from .points import COVER, ENTRIES, FLAT, load_m1, minutes, rate, signals
from .scalping import PERIODS, TIMEFRAMES, prepare
from .trend import signal_bars

ARM, LOOKBACK, NEED = 0.5, 6, 1.0
STOPS = ("$10", "volatility")
NEED_T = 3.3


def true_range(high, low, close) -> pd.Series:
    prev = close.shift()
    return pd.concat([high - low, (high - prev).abs(), (low - prev).abs()], axis=1).max(axis=1)


def movement(bars: pd.DataFrame) -> dict:
    """Move over the last 6 five-minute candles, in ATRs, known at each candle's close. Keyed by the candle's number."""
    atr = true_range(bars.high, bars.low, bars.close).rolling(20).mean()
    return {"five": minutes(bars)["t"] // 300, "move": (bars.close.diff(LOOKBACK) / atr).to_numpy()}


def daily_unit(bars: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    """1/9 of the 20-day ATR, by day number, using finished days only."""
    d, _ = signal_bars(bars, "1D")
    unit = (true_range(d.high, d.low, d.close).rolling(20).mean() / 9).shift()
    return d.index.as_unit("s").asi8 // 86400, unit.to_numpy()


def follow(m: dict, mv: dict, j: int, last: int, side: int, risk: float) -> tuple[int, float, str]:
    entry = m["open"][j]
    o, c = ((m[k][j:last + 1] - entry) * side for k in ("open", "close"))
    good, bad = ((m[k][j:last + 1] - entry) * side for k in (("high", "low") if side == 1 else ("low", "high")))
    five = m["t"][j:last + 1] // 300
    stop, best, first = -risk, 0.0, 0
    while True:
        end = int(np.searchsorted(five, five[first], side="right")) - 1
        hit = bad[first:end + 1] <= stop
        if hit.any():
            k = first + int(hit.argmax())
            return j + k, entry + side * min(o[k], stop), "stop loss" if stop == -risk else "trailing stop"
        best = max(best, good[first:end + 1].max())
        if end == len(o) - 1:
            return last, entry + side * c[-1], "end of day"
        if best >= ARM * risk:
            at = np.searchsorted(mv["five"], five[end])
            if not mv["move"][at] * side >= NEED:
                return j + end, entry + side * c[end], "momentum faded"
        if best >= risk:
            stop = max(stop, COVER, best - risk)
        first = end + 1


def simulate(m: dict, mv: dict, d: pd.DataFrame, side: pd.Series, unit=None) -> pd.DataFrame:
    """unit is None for a $10 stop, or the result of daily_unit."""
    t, picked = m["t"], side[side != 0]
    ends = pd.DatetimeIndex(d.ends[side != 0]).as_unit("s").asi8
    free, rows = 0, []
    for j, end, s in zip(np.searchsorted(t, ends), ends, picked):
        if j < free or j >= len(t) or t[j] - end > 300:
            continue
        last = int(np.searchsorted(t, t[j] // 86400 * 86400 + FLAT * 60)) - 1
        risk = 10.0 if unit is None else unit[1][np.searchsorted(unit[0], t[j] // 86400)]
        if last <= j or np.isnan(risk):
            continue
        i, exit_, why = follow(m, mv, j, last, s, risk)
        best = ((m["high"][j:i].max() - m["open"][j]) if s == 1 else (m["open"][j] - m["low"][j:i].min())) if i > j else 0.0
        rows.append((m["utc"][j], m["utc"][i], s, m["open"][j], exit_, risk, False, best, why))
        free = i + 1
    x = pd.DataFrame(rows, columns=["entry_time", "exit_time", "side", "entry", "exit", "risk", "limit_fill", "best", "why"])
    for k in ("entry_time", "exit_time"):
        x[k] = pd.to_datetime(x[k], unit="s", utc=True)
    return x


def test(job: tuple[str, str]) -> list[dict]:
    name, entry = job
    bars, m = load(), load_m1()
    d, mv, unit = prepare(bars, TIMEFRAMES[name]), movement(bars), daily_unit(bars)
    side, rows = signals(d, entry), []
    for stop in STOPS:
        trades = simulate(m, mv, d, side, None if stop == "$10" else unit)
        for period, (a, b) in {**PERIODS, "2026 only": ("2026-01-01", "2027-01-01"), "all": ("2009-08-01", "2027-01-01")}.items():
            x = trades[(trades.entry_time >= pd.Timestamp(a, tz="UTC")) & (trades.entry_time < pd.Timestamp(b, tz="UTC"))]
            r = rate(x, period.startswith("choose"))
            if period.startswith("choose"):
                r["passes"] = r["passes"] and r["t"] >= NEED_T
            net = (x.exit - x.entry) * x.side - 0.50
            rows.append({"stop": stop, "period": period, "entry": entry, "tf": name, **r, "avg": round(net.mean(), 2),
                         "avg_stop": round(x.risk.mean(), 1), **{w: round((x.why == w).mean() * 100) for w in
                                                                ("stop loss", "trailing stop", "momentum faded", "end of day")},
                         "faded_avg": round(net[x.why == "momentum faded"].mean(), 2)})
    return rows


def main() -> None:
    load_m1()
    with ProcessPoolExecutor(4) as pool:
        table = pd.DataFrame(sum(pool.map(test, [(n, e) for n in TIMEFRAMES for e in ENTRIES]), []))
    pd.set_option("display.width", 250)
    for (stop, period), x in table.groupby(["stop", "period"], sort=False):
        print(f"\n{stop}, {period}\n{x.drop(columns=['stop', 'period']).to_string(index=False)}")
    if len(sys.argv) > 1:
        table.to_csv(sys.argv[1], index=False)


if __name__ == "__main__":
    main()
