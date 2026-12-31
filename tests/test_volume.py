"""Relative volume must use only finished days before, and the filters must remove exactly what they say."""
import numpy as np
import pandas as pd

from goldbot.levels_filter import lines, simulate
from goldbot.luxlayout import features
from goldbot.volume import relative
from test_confluence import BARS, M

D = lines(features(BARS, 900))
TICKS = pd.Series(np.random.default_rng(3).integers(1, 90, len(M["t"])), index=pd.to_datetime(M["t"], unit="s"))


def test_relative_volume():
    x = relative(TICKS, D.index, 900)
    i = np.flatnonzero(x.rv.notna())[-1]
    at = D.index[i]
    own = TICKS[(TICKS.index >= at) & (TICKS.index < at + pd.Timedelta(minutes=15))].sum()
    before = x.ticks[(D.index < at) & (D.index.time == at.time())].iloc[-20:]
    assert x.ticks.iloc[i] == own and np.isclose(x.rv.iloc[i], own / before.mean())


def test_no_look_ahead():
    cut = D.index[len(D) * 3 // 4]
    a, b = relative(TICKS, D.index, 900), relative(TICKS[TICKS.index < cut], D.index[D.index < cut], 900)
    pd.testing.assert_frame_equal(a[a.index < cut], b, check_freq=False)


def test_block_at_the_touch():
    rv = relative(TICKS, D.index, 900).rv
    now, d = simulate(M, D, "di", "tp2"), D.assign(block=rv > 1.0)
    x = simulate(M, d, "di", "tp2")
    at = dict(zip(M["utc"], M["t"]))
    k = np.searchsorted(D.end.to_numpy(), [at[v] for v in x.entry_time], side="right") - 1
    assert 0 < len(x) != len(now) and not d.block.to_numpy()[k].any()
    pd.testing.assert_frame_equal(now, simulate(M, D.assign(block=False), "di", "tp2"))
