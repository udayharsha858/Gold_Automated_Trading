import numpy as np
import pandas as pd
import pytest

from goldbot.points import minutes
from goldbot.scalp_v2 import ENTRIES, WINDOWS, follow, orders, prepare, rate, simulate
from test_goldbot import random_walk
from test_points import path

BARS = random_walk(420, seed=11)
CUT = pd.Timestamp("2025-01-06 15:35", tz="UTC")
D5 = prepare(BARS, 300)


def run(closes, exit_, side=1, limit=False, ema=None):
    m = path(*closes)
    if side == -1:
        m = {**m, "open": 200 - m["open"], "close": 200 - m["close"], "high": 200 - m["low"], "low": 200 - m["high"]}
    five = m["close"][4::5]
    e = np.full(len(five), 100.0 - 50 * side) if ema is None else (np.array(ema, float) if side == 1 else 200 - np.array(ema, float))
    d = {"at": {(i + 1) * 300: i for i in range(len(five))}, "close": five, "ema20": e}
    i, p, lim, why = follow(m, d, 0, len(closes) - 1, side, 100.0, 10.0, exit_, 300, limit)
    return i, (p if side == 1 else 200 - p), lim, why


@pytest.mark.parametrize("side", (1, -1))
def test_exits(side):
    assert run([105, 121, 125], "plain", side) == (1, 120, True, "target")
    assert run([95, 89, 125], "plain", side) == (1, 90, False, "stop loss")
    assert run([101, 102, 103], "plain", side) == (2, 103, False, "end of day")
    # +6 at a candle close, then a close back across the average
    assert run([101, 102, 103, 104, 106, 105, 105, 104, 103, 102, 120], "movement", side, ema=[100, 104]) == (9, 102, False, "movement faded")
    # +15 at a candle close puts the stop at +5
    assert run([102, 104, 108, 112, 115, 112, 109, 104, 103, 102, 120], "movement", side) == (7, 105, False, "trailing stop")


@pytest.mark.parametrize("entry", [e for e in ENTRIES if e != "random"])
def test_no_lookahead(entry):
    early = prepare(BARS[BARS.index < CUT], 300).iloc[:-1]
    a, la, _ = orders(D5, entry)
    b, lb, _ = orders(early, entry)
    n = len(early)
    assert (b[:n - 300] != 0).sum() > 5 and (a[:n] == b).all()
    on = b != 0
    assert np.allclose(la[:n][on], lb[on], equal_nan=True)


def test_two_trades_a_day_inside_the_hours():
    m = minutes(BARS)
    for entry in ENTRIES:
        for exit_ in ("plain", "movement"):
            x = simulate(m, D5, entry, exit_, 300, 0.3)
            assert x.groupby("day").size().max() <= 2
            at = (m["t"][np.searchsorted(m["utc"], x.entry_time)] % 86400) // 60
            assert all(any(a <= k <= b for a, b in WINDOWS) for k in at)
            assert (x.entry_time.to_numpy()[1:] > x.exit_time.to_numpy()[:-1]).all()
            if len(x) > 100:
                free = (x.exit - x.entry) * x.side / x.R
                assert abs(free.mean() / free.std() * len(x) ** 0.5) < 3.5
                assert rate(x, "oanda")["avg_r"] > rate(x, "usual")["avg_r"] > rate(x, "double")["avg_r"]
