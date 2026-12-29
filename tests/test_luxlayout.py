import numpy as np
import pytest

from goldbot.confluence import COVER, OPEN, SHUT
from goldbot.luxlayout import ENTRIES, EXITS, PER_DAY, account, features, follow, simulate
from test_confluence import BARS, CUT, M

D = features(BARS, 300)


def test_no_lookahead():
    early = features(BARS[BARS.index < CUT], 300).iloc[:-1]
    for k in [e for e in ENTRIES if e != "random"] + ["R", "step", "trace", "rsi"]:
        assert np.allclose(D[k].to_numpy()[:len(early)].astype(float), early[k].to_numpy().astype(float), equal_nan=True), k


def test_follow():
    assert list(follow(np.array([10.0, 11, 13, 12.5, 9]), np.full(5, 2.0))) == [10, 10, 11, 11, 11]


@pytest.mark.parametrize("exit_", EXITS)
def test_trades_follow_the_rules(exit_):
    for entry in ENTRIES:
        x = simulate(M, D, entry, exit_)
        gain = (x.exit - x.entry) * x.side
        minute = np.searchsorted(M["utc"], x.entry_time)
        assert (x.entry == M["open"][minute]).all() and (x.entry_time.to_numpy()[1:] > x.exit_time.to_numpy()[:-1]).all()
        assert x.groupby("day").size().max() <= PER_DAY and ((M["t"][minute] % 86400 // 60 >= OPEN) & (M["t"][minute] % 86400 // 60 <= SHUT + 5)).all()
        assert (gain[x.why == "movement weak"] > COVER).all() and (x.held[x.why == "target"] >= 60).all()
        assert np.allclose(gain[x.why == "target"], 1.5 * x.R[x.why == "target"])


def test_account():
    x = simulate(M, D, "random", "target")
    days = np.unique(D.day)
    assert account(x, np.full(len(x), 1.5), 0.02, days)["lost_first"] == 0
    assert account(x, np.full(len(x), -1.0), 0.02, days)["reached_+8%"] == 0
