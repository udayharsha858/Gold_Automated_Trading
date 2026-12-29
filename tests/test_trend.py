import numpy as np
import pandas as pd
import pytest

from goldbot.config import CostConfig
from goldbot.trend import TrendConfig, daily_bars, run_trend
from test_goldbot import random_walk

FREE = CostConfig(0, 0)
NO_SWAP = TrendConfig(long_swap=0, short_swap=0)


def path(daily):
    """Hourly bars that move in a straight line through the given daily closes."""
    idx = pd.date_range("2024-01-01", periods=len(daily) * 24, freq="h", tz="UTC")
    p = np.interp(np.arange(len(idx) + 1), np.arange(len(daily)) * 24, daily)
    return pd.DataFrame({"open": p[:-1], "high": np.maximum(p[:-1], p[1:]),
                         "low": np.minimum(p[:-1], p[1:]), "close": p[1:]}, index=idx)


def test_sunday_evening_belongs_to_monday():
    idx = pd.DatetimeIndex(["2024-07-14 22:30", "2024-07-15 10:00"], tz="UTC")
    b = pd.DataFrame({"open": 1.0, "high": 1.0, "low": 1.0, "close": 1.0}, index=idx)
    assert list(daily_bars(b)[0].index) == [pd.Timestamp("2024-07-15")]


def test_rides_a_trend_and_exits_on_reversal():
    up = np.linspace(1800, 2400, 100)
    down = np.linspace(2390, 2100, 20)
    t, eq, _ = run_trend(path(np.r_[up, down]), NO_SWAP, costs=FREE)
    assert t.iloc[0].side == 1 and t.iloc[0].r > 5
    assert t.iloc[0].exit < 2400 and eq.iloc[-1] > 10_000


def test_short_and_long_only():
    down = path(np.linspace(2400, 1800, 100).tolist() + np.linspace(1810, 2100, 20).tolist())
    assert run_trend(down, NO_SWAP, costs=FREE)[0].iloc[0].side == -1
    assert run_trend(down, TrendConfig(allow_short=False), costs=FREE)[0].empty


def test_swap_lowers_result():
    b = path(np.r_[np.linspace(1800, 2400, 100), np.linspace(2390, 2100, 20)])
    free = run_trend(b, NO_SWAP, costs=FREE)[0].r.iloc[0]
    assert run_trend(b, TrendConfig(), costs=FREE)[0].r.iloc[0] < free


def test_future_bars_do_not_change_past_trades():
    bars = random_walk(300)
    cut = pd.Timestamp("2024-08-01", tz="UTC")
    a = run_trend(bars)[0]
    b = run_trend(bars[bars.index < cut])[0]
    assert len(b) > 2
    pd.testing.assert_frame_equal(a.iloc[:len(b)], b)


def test_no_edge_in_noise():
    rs = pd.concat([run_trend(random_walk(400, s), NO_SWAP, costs=FREE)[0].r for s in range(8)])
    assert len(rs) > 50 and rs.mean() / (rs.std() / len(rs) ** 0.5) < 2.5
    assert rs.min() > -2.2   # gaps can lose a little more than 1R
