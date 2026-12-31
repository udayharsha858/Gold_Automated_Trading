"""Breakeven, half close and trailing by hand, and the unchanged rule."""
import numpy as np
import pandas as pd

from goldbot.confluence import results
from goldbot.levels_filter import lines, simulate as plain
from goldbot.luxlayout import features
from goldbot.partial_exit import after_trigger, longest, simulate
from test_confluence import BARS, M


def bars(high, low):
    return {"high": np.array(high, float), "low": np.array(low, float), "open": np.array(low, float) + 0.5, "close": np.array(low, float) + 0.5}


def test_after_trigger():
    m = bars([114, 116, 125, 113, 101], [112, 113, 116, 111, 99])              # a buy at 100 with R = 10
    assert after_trigger(m, 1, 100, 10, 127, 0, 4, False) == (4, 99.5, False)  # breakeven is 100.5, the minute opens below it
    assert after_trigger(m, 1, 100, 10, 124, 0, 4, False) == (2, 124, True)
    assert after_trigger(m, 1, 100, 10, None, 0, 4, True) == (3, 111.5, False) # best 125, so the stop is at 115; the open is worse
    assert longest(np.array([1, 1, 0, 1, 1, 1, 0], bool)) == 3


def test_now_is_the_demo_rule_and_breakeven_only_changes_trades_that_get_halfway():
    d = lines(features(BARS, 900), level=25)
    base, now = plain(M, d, "di", "tp2"), simulate(M, d, "now", None)
    np.testing.assert_allclose(now.r, results(base, "bright")[0])
    both = now.merge(simulate(M, d, "breakeven", "halfway"), on="signal", suffixes=("", "_new"))
    changed = both[both.r != both.r_new]
    assert len(changed) and changed.r_new.min() > -0.5
    assert (both.r_new[both.r > 2] <= both.r[both.r > 2] + 1e-9).all()
