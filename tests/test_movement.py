import numpy as np
import pandas as pd
import pytest

from goldbot.movement import daily_unit, follow, movement, simulate
from goldbot.points import minutes, signals
from goldbot.scalping import prepare, score
from test_goldbot import random_walk
from test_points import path

BARS = random_walk(420, seed=11)


@pytest.mark.parametrize("closes, moves, minute, price, why", [
    ([102, 103, 104, 103, 102, 95, 89], [0, 0], 6, 90, "stop loss"),                       # never +5: no movement check
    ([102, 103, 106, 105, 104, 120], [0.9, 9], 4, 104, "momentum faded"),                  # +5 seen, too little movement
    ([102, 103, 106, 105, 104, 95, 89], [1.0, 9], 6, 90, "stop loss"),                     # still moving: held
    ([102, 106, 112, 111, 110, 105, 101], [2, 2], 6, 102, "trailing stop"),                # +10 seen: 10 behind 112
    ([102, 106, 110.2, 109, 108, 105, 100], [2, 2], 6, 100.5, "trailing stop"),            # never a loss after that
    ([101, 102, 103], [9], 2, 103, "end of day"),
])
@pytest.mark.parametrize("side", (1, -1))
def test_exit_rules(closes, moves, minute, price, why, side):
    m, mv = path(*closes), {"five": np.arange(len(moves)), "move": np.array(moves, float) * side}
    if side == -1:
        m = {**m, "open": 200 - m["open"], "close": 200 - m["close"], "high": 200 - m["low"], "low": 200 - m["high"]}
        price = 200 - price
    assert follow(m, mv, 0, len(closes) - 1, side, 10.0) == (minute, pytest.approx(price), why)


def test_no_lookahead():
    cut = pd.Timestamp("2025-01-06 15:35", tz="UTC")
    part = BARS[BARS.index < cut]
    whole = [simulate(minutes(b), movement(b), prepare(b, "15min"), signals(prepare(b, "15min"), "pullback"), daily_unit(b)) for b in (BARS, part)]
    done = whole[1][whole[1].exit_time < cut - pd.Timedelta(hours=1)]
    assert len(done) > 10
    pd.testing.assert_frame_equal(whole[0].iloc[:len(done)].reset_index(drop=True), done.reset_index(drop=True))


def test_no_edge_in_noise():
    m, d, mv = minutes(BARS), prepare(BARS, "5min"), movement(BARS)
    for entry in ("pullback", "sweep", "random"):
        for unit in (None, daily_unit(BARS)):
            x = simulate(m, mv, d, signals(d, entry), unit)
            assert len(x) > 100 and abs(score(x, 0)["t"]) < 3.5
