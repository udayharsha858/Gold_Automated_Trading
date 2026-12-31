"""The entry checks look at finished candles only and do what the plan says."""
import numpy as np
import pandas as pd

from goldbot.confluence import confirmed
from goldbot.entry_momentum import CANDLES, against, alone, build, wait_dip, wait_sl1
from goldbot.levels_filter import arrays, lines, simulate
from goldbot.luxlayout import features
from goldbot.managed_against import Manager
from test_confluence import BARS, M

D5, D15 = features(BARS, 300), lines(features(BARS, 900), level=25)
S5, S15 = (confirmed(BARS, d.end.to_numpy())[1] for d in (D5, D15))


def candle(d, utc):
    """The last finished candle at an entry."""
    return np.searchsorted(d.end.to_numpy(), M["t"][np.searchsorted(M["utc"], utc)], side="right") - 1


def test_momentum_and_both():
    for version in ("momentum", "both"):
        d5, d15, enter = build(D5, D15, S5, S15, version)
        assert enter is None
        x = simulate(M, d15, "di", "tp2")
        k, s = candle(D15, x.entry_time), x.side.to_numpy()
        hot = np.where(s == 1, D15.rsi.to_numpy()[k] < 30, D15.rsi.to_numpy()[k] > 70)
        assert len(x) and not (hot if version == "momentum" else hot & S15[k] & (D15.way.to_numpy()[k] == -s)).any()
        on = d5.dip != 0
        assert not (against(D5)[on] == -d5.dip[on]).any() and (version == "momentum" or S5[on].all())


def test_wait_on_5m():
    new, dip, r, way = wait_dip(D5), D5.dip.to_numpy(), D5.rsi.to_numpy(), D5.way.to_numpy()
    assert (new != 0).any()
    for k in np.flatnonzero(new):
        i = np.arange(max(k - CANDLES, 0), k)
        assert ((dip[i] == new[k]) & ((r[k] - r[i]) * new[k] > 0)).any() and way[k] == new[k]


def test_wait_on_sl1():
    enter, a = wait_sl1(D15.rsi.to_numpy()), arrays(D15)
    x = alone(M, D15, Manager(M, D15, S15, "v1.30"), enter)
    assert len(x) > 3
    k, s = candle(D15, x.entry_time), x.side.to_numpy()
    assert (a["end"][k] == M["t"][np.searchsorted(M["utc"], x.entry_time)]).all()       # opens right after a finished candle
    assert (a["support"][k] != -s).all() and (k > x.signal).all() and (x.R >= 6).all()
    level = a["close"][x.signal] - s * 2.1 * a["R"][x.signal]
    np.testing.assert_allclose(x.entry - s * x.R, level)
