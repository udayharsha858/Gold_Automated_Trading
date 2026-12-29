import numpy as np
import pandas as pd
import pytest

from goldbot.luxstyle import IDEAS, breaks, gaps, order_blocks, signals, simulate, trail


def candles(n=3000):
    rng = np.random.default_rng(3)
    c = 2000 + rng.normal(0, 3, n).cumsum()
    o = np.r_[c[0], c[:-1]]
    return pd.DataFrame({"open": o, "high": np.maximum(o, c) + rng.random(n), "low": np.minimum(o, c) - rng.random(n), "close": c},
                        index=pd.date_range("2024-01-01", periods=n, freq="h"))


@pytest.mark.parametrize("idea", [i for i in IDEAS if i != "random"])
def test_signals_never_change_when_later_candles_arrive(idea):
    d = candles()
    full = signals(d, idea)
    assert (full["side"] != 0).sum() > 5
    for cut in (700, 1501, 2333):
        part = signals(d[:cut], idea)
        for k in ("side", "stop", "leave"):
            np.testing.assert_allclose(part[k], full[k][:cut])
        if full["target"]:
            np.testing.assert_allclose(part["target"][0], full["target"][0][:cut])


def test_trail_flips_on_a_close_through_it():
    level, way = trail(np.array([100., 105, 103, 101.9, 101]), np.ones(5))
    assert list(way) == [1, 1, 1, -1, -1] and list(level) == [97, 102, 102, 104.9, 104]


def test_break_needs_a_confirmed_swing_and_counts_once():
    h = np.array([1., 2, 5, 2, 1, 4, 6, 7])
    side, origin = breaks(h, h - 0.5, h - 0.2, 2)
    assert list(side) == [0, 0, 0, 0, 0, 0, 1, 0] and origin[6] == 2


def test_gap_and_block_returns():
    h, l = np.array([10., 13, 15, 16, 12]), np.array([9., 10, 12, 13.2, 11])
    side, stop = gaps(h, l, np.array([9.5, 12.5, 14, 15, 11.5]), np.ones(5), np.ones(5, int))
    assert list(side) == [0, 0, 0, 0, 1] and stop[4] == 9.75
    n = 4
    h, l, c = np.array([10., 8, 12, 9]), np.array([9., 7, 10, 7.5]), np.array([9.5, 7.8, 11.5, 8.5])
    side, stop = order_blocks(h, l, c, np.ones(n), np.array([0, 0, 1, 0]), np.zeros(n, int), np.ones(n, int))
    assert side[3] == 1 and stop[3] == 6.75


def hour_data(closes):
    d = pd.DataFrame({k: np.array(closes, float) for k in ("open", "high", "low", "close")},
                     index=pd.date_range("2024-01-01", periods=len(closes), freq="h"))
    return d, pd.Series(d.index, index=d.index)


def test_flip_reverses_at_the_same_open_and_stop_comes_first():
    d, start = hour_data([100, 101, 105, 104, 103, 90, 90])
    side = np.array([1, 0, -1, 0, 0, 0, 0])
    x = simulate(d, d, start, {"side": side, "stop": np.array([95., 0, 110, 0, 0, 0, 0]), "reward": 2.0, "target": None, "leave": side})
    assert list(x.entry) == [101, 104] and list(x.exit) == [104, 90] and list(x.limit_fill) == [False, True]
    d.loc[d.index[2], ["high", "low"]] = [200, 50]
    x = simulate(d, d, start, {"side": np.array([1, 0, 0, 0, 0, 0, 0]), "stop": np.full(7, 95.), "reward": 2.0, "target": None, "leave": side * 0})
    assert list(x.exit) == [95]
