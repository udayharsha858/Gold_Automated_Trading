"""The SL1 filters: the plain rule must be the one already tested, and each filter must do what the plan says."""
import numpy as np
import pandas as pd

from goldbot import levels
from goldbot.levels_filter import ENTRIES, lines, simulate
from goldbot.luxlayout import features
from test_confluence import BARS, M

D = lines(features(BARS, 900))


def test_plain_is_the_same_as_levels():
    for exit_ in ("tp1", "tp2"):
        a, b = levels.simulate(M, D, "lux", "touch", exit_, True), simulate(M, D, "plain", exit_)
        pd.testing.assert_frame_equal(a[["entry_time", "exit_time", "side", "entry", "exit"]], b[["entry_time", "exit_time", "side", "entry", "exit"]])


def test_filters():
    end, at = D.end.to_numpy(), dict(zip(M["utc"], M["t"]))
    for entry in ENTRIES[1:]:
        x = simulate(M, D, entry, "tp2")
        k = np.searchsorted(end, [at[v] for v in x.entry_time], side="right") - 1
        assert len(x) > 5
        if entry != "cross":
            assert (D.support.to_numpy()[k] != -x.side).all()
        if entry != "di":
            sl1 = D.close.to_numpy()[x.signal] - x.side * D.R.to_numpy()[x.signal]
            assert (D.cross.to_numpy()[k] == x.side).all()
            assert ((D.close.to_numpy()[k] - sl1) * x.side <= 0.5 * D.R.to_numpy()[x.signal] + 1e-9).all()


def test_no_look_ahead():
    cut = D.end.iloc[len(D) * 3 // 4]
    early = BARS[:pd.Timestamp(M["utc"][np.searchsorted(M["t"], cut)], unit="s", tz="UTC")] if BARS.index.tz else BARS
    d = lines(features(early, 900))
    n = len(d) - 2
    assert (d.support.to_numpy()[:n] == D.support.to_numpy()[:n]).all() and (d.cross.to_numpy()[:n] == D.cross.to_numpy()[:n]).all()
