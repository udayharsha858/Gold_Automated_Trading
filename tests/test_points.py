import numpy as np
import pandas as pd
import pytest

from goldbot.points import ENTRIES, follow, minutes, signals, simulate
from goldbot.scalping import prepare, score
from test_goldbot import random_walk

BARS = random_walk(420, seed=11)
CUT = pd.Timestamp("2025-01-06 15:35", tz="UTC")


def path(*closes):
    """Minutes that open at the previous close and go straight to the next one, starting at 100."""
    c = np.array(closes, float)
    o = np.concatenate([[100.0], c[:-1]])
    return {"t": np.arange(len(c)) * 60, "open": o, "high": np.maximum(o, c), "low": np.minimum(o, c), "close": c}


@pytest.mark.parametrize("closes, hold, minute, price", [
    ([105, 116, 120], False, 1, 115),                                # target 15
    ([105, 89, 120], False, 1, 90),                                  # stop 10
    ([105, 111, 108, 107, 106, 130], True, 4, 106),                  # +10 seen, candle falls back: close
    ([105, 111, 112, 113, 114, 101, 90], True, 5, 104),              # held, stop is 10 behind the best price (114)
    ([105, 111, 112, 113, 110, 101, 100.4], True, 5, 103),
    ([105, 111, 112, 113, 114, 120, 124, 126, 128, 130, 119], True, 10, 120),   # the stop follows the trend
    ([105, 111, 89, 113, 114, 120], True, 2, 90),                    # stopped before the candle closed
    ([101, 102, 103], True, 2, 103),                                 # end of the day
])
@pytest.mark.parametrize("side", (1, -1))
def test_exit_rules(closes, hold, minute, price, side):
    m = path(*closes)
    if side == -1:
        m = {**m, "open": 200 - m["open"], "close": 200 - m["close"], "high": 200 - m["low"], "low": 200 - m["high"]}
        price = 200 - price
    i, exit_, limit = follow(m, 0, len(closes) - 1, side, 10.0, hold)
    assert (i, exit_, limit) == (minute, pytest.approx(price), not hold and minute == 1 and closes[1] == 116)


@pytest.mark.parametrize("entry", [e for e in ENTRIES if e != "random"])
def test_no_lookahead(entry):
    d, part = prepare(BARS, "15min"), BARS[BARS.index < CUT]
    early = signals(prepare(part, "15min"), entry).iloc[:-1]
    assert (early != 0).sum() > 5
    assert (signals(d, entry).loc[early.index] == early).all()


def test_no_edge_in_noise():
    m, d = minutes(BARS), prepare(BARS, "5min")
    for entry in ENTRIES:
        for hold in (False, True):
            x = simulate(m, d, signals(d, entry), 10.0, False, hold)
            assert (x.entry_time.iloc[1:].to_numpy() > x.exit_time.iloc[:-1].to_numpy()).all()
            if len(x) > 100:
                assert abs(score(x, 0)["t"]) < 3.5, (entry, hold)
