"""The exits on the way to a far target: known only from finished candles, and only the exit changes."""
import numpy as np
import pandas as pd

from goldbot.levels_filter import COLUMNS, arrays, lines, simulate
from goldbot.luxlayout import features
from goldbot.volume_exit import READINGS, moments, profile, readings, sl1_trades
from test_confluence import BARS, M

D = lines(features(BARS, 900))
TICKS = pd.Series(np.random.default_rng(3).integers(1, 90, len(M["t"])), index=pd.to_datetime(M["t"], unit="s"))
SAYS = readings(M, D, TICKS, 900)
A = {**arrays(D), "low": D.low.to_numpy(), "high": D.high.to_numpy(), "starts": np.searchsorted(M["t"], D.end)}


def test_profile():
    low, middle, high = profile(np.array([1.0, 2, 2, 2, 3]), np.array([1.0, 5, 5, 5, 1]))
    assert low <= 2 <= high and high - low < 0.1 and abs(middle - 2) < 0.05


def test_readings_use_only_finished_candles():
    n = len(D) * 3 // 4
    cut = int(np.searchsorted(M["t"], D.end.iloc[n - 1]))
    early = readings({k: v[:cut] for k, v in M.items()}, D.iloc[:n], TICKS.iloc[:cut], 900)
    for s in (1, -1):
        for name in READINGS:
            assert 0 < SAYS[s][name].sum() < len(D)
            np.testing.assert_array_equal(early[s][name], SAYS[s][name][:n])


def test_vwap_and_delta_by_hand():
    i = len(D) - 40
    end, t = D.end.iloc[i], M["t"]
    day, hour = (t < end) & (t // 86400 == (end - 60) // 86400), (t < end) & (t >= end - 3600)
    v = TICKS.to_numpy()
    typical = (M["high"] + M["low"] + M["close"]) / 3
    assert SAYS[1]["vwap"][i] == (D.close.iloc[i] < (typical[day] * v[day]).sum() / v[day].sum())
    assert SAYS[1]["delta"][i] == ((np.sign(M["close"] - M["open"])[hour] * v[hour]).sum() < 0)


def test_exits():
    now = sl1_trades(M, D, A, SAYS, "now")
    pd.testing.assert_frame_equal(now[COLUMNS], simulate(M, D, "di", "tp2"))
    turn = sl1_trades(M, D, A, SAYS, "turn").set_index("signal")
    same = now.set_index("signal").join(turn, rsuffix="_new", how="inner")
    cut = same[same.why_new == "closed in the middle"]
    assert len(cut) and (cut.entry == cut.entry_new).all() and (cut.exit_time_new < cut.exit_time).all()
    assert ((cut.exit_new - cut.entry) * cut.side > 0.5).all() and (cut.k == cut.k_new).all()
    for x in cut.itertuples():
        at, e = (int(np.searchsorted(M["utc"], v)) for v in (x.entry_time, x.exit_time_new))
        good = M["high"] if x.side == 1 else M["low"]
        assert ((good[at + 1:e + 1] - x.entry) * x.side).max() >= x.R and M["close"][e] == x.exit_new
