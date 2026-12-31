import numpy as np
import pytest

from goldbot.low_stop import stops, swing_low
from goldbot.luxlayout import features, simulate
from test_confluence import BARS, CUT, M

D = features(BARS, 300)


def test_swing_low():
    low = np.array([9.0, 8, 5, 8, 9, 7, 9, 9, 6.5, 4])
    out = swing_low(low, 1)
    assert np.isnan(out[:3]).all() and list(out[3:9]) == [5, 5, 5, 7, 7, 5] and np.isnan(out[9])


@pytest.mark.parametrize("version", ("candle", "swing", "further"))
def test_stops(version):
    early = features(BARS[BARS.index < CUT], 300).iloc[:-1]
    level = stops(D, version)
    assert np.allclose(level[:len(early)], stops(early, version), equal_nan=True)                # no lookahead
    on = D.dip != 0
    assert ((D.close - level) * D.dip)[on].gt(0).all()
    if version == "further":
        assert ((D.close - level) * D.dip - D.R)[on].ge(-1e-9).all()
    x = simulate(M, D.assign(stop=level), "dip", "move")
    lost = x[(x.why == "stop loss") & ((x.exit - x.entry) * x.side < 0)]
    assert len(lost) and ((lost.exit - (lost.entry - lost.side * lost.R)) * lost.side <= 1e-9).all()
