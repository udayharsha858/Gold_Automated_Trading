import numpy as np

from goldbot.bias import ENTRIES, line_break, signs
from test_confluence import BARS, CUT

D = signs(BARS, 300)


def test_no_lookahead():
    early = signs(BARS[BARS.index < CUT], 300).iloc[:-1]
    for k in ENTRIES + ("line",):
        assert np.array_equal(D[k].to_numpy()[:len(early)], early[k].to_numpy()), k


def test_signs_agree():
    for k in ENTRIES:
        on = D[D[k] != 0]
        assert len(on) and (on[k] == on.way).all()
    assert set(D.index[D.three != 0]) <= set(D.index[D["any"] != 0]) and set(D.index[D.two != 0]) <= set(D.index[D["any"] != 0])


def test_line_break():
    h = np.r_[1:8, 20, 7:1:-1, 2:7, 14, 6:1:-1, np.linspace(2, 3, 20)].astype(float)      # swing highs 20 at 7 and 14 at 19: down 0.5 a candle
    c = np.full(len(h), 1.0)
    c[30] = 8.4                                                                       # the line is at 8.5 here
    c[31] = 8.1                                                                       # and at 8.0 here
    c[33] = 9
    assert list(np.flatnonzero(line_break(h, c))) == [31]
