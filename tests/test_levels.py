import numpy as np
import pandas as pd
import pytest

from goldbot.levels import EXITS, ENTRIES, STOP, pattern, simulate
from goldbot.luxlayout import features
from test_confluence import BARS, M

D = features(BARS, 300)


@pytest.mark.parametrize("entry", ENTRIES)
def test_trades(entry):
    for exit_ in EXITS:
        x = simulate(M, D, "lux", entry, exit_)
        gain = (x.exit - x.entry) * x.side
        assert len(x) > 50 and (x.entry_time.to_numpy()[1:] > x.exit_time.to_numpy()[:-1]).all() and x.groupby("day").size().max() <= 5
        assert (gain[x.why == "stop beyond SL2"] <= -x.R[x.why == "stop beyond SL2"] + 1e-9).all() and (x.held[x.limit_out] >= 60).all()
        assert (gain[x.why.isin(["TP1", "TP2", "movement weak after TP1"])] > 0).all()


def by_hand(path, exit_, entry):
    """One buy signal at 100 with D = 1, then one price a minute."""
    n = 40
    day = 20000 * 86400
    t = day + 600 * 60 + 60 * np.arange(1440 - 600)
    p = np.r_[path, np.full(len(t) - len(path), path[-1])].astype(float)
    m = {"t": t, "utc": t, "open": p, "high": p, "low": p, "close": p}
    ends = day + 600 * 60 + 300 * np.arange(n)
    d = pd.DataFrame({"end": ends, "day": 20000, "minute": 600 + 5 * np.arange(n), "close": 100.0, "R": 1.0, "step": 0, "lux": 0})
    d.loc[0, "lux"] = 1
    return simulate(m, d, "lux", entry, exit_).iloc[0], pattern(m, d, "lux").iloc[0]


def test_by_hand():
    path = [100, 99.5, 99, 98.5, 100, 101, 101.5, 102, 102]          # touches SL1, turns, TP1, TP2
    x, seen = by_hand(path, "tp1", "market")
    assert (x.entry, x.exit, x.why) == (100, 101, "TP1") and np.isclose(x.R, STOP) and seen.touch_tp1 and seen.tp1_tp2 and not seen.sl2
    x, _ = by_hand(path, "hold", "touch")
    assert (x.entry, x.exit, x.why) == (99, 102, "TP2") and np.isclose(x.R, STOP - 1)
    x, seen = by_hand([100, 99, 98, 97.5, 101], "tp2", "touch")
    assert (x.exit, x.why) == (97.5, "stop beyond SL2") and seen.touch_sl2 and not seen.tp1
    x, _ = by_hand([100, 100.5, 101, 100.6, 100.4, 99], "hold", "market")
    assert (x.exit, x.why) == (100.4, "back to entry after TP1")
