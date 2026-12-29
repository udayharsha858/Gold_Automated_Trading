import numpy as np
import pandas as pd
import pytest

from goldbot.confluence import ENTRIES, EXITS, FLAT, OPEN, SHUT, prepare, rate, simulate, structure
from goldbot.data import to_m5
from goldbot.points import minutes
from test_goldbot import random_walk



def one_minute(bars, seed=5):
    """Four more prices inside each 5-minute bar, a random walk between opens."""
    rng = np.random.default_rng(seed)
    o = bars.open.to_numpy()
    part = np.linspace(0, 1, 6)[:-1]
    noise = np.cumsum(rng.normal(0, 0.2, (len(o), 5)), axis=1)
    noise -= noise[:, :1]
    opens = (o[:, None] + (np.r_[o[1:], o[-1]] - o)[:, None] * part + noise).ravel()
    closes = np.r_[opens[1:], opens[-1]]
    when = (bars.index.as_unit("s").asi8[:, None] + np.arange(5) * 60).ravel()
    wick = np.abs(rng.normal(0, 0.1, (2, len(opens))))
    return pd.DataFrame({"open": opens, "high": np.maximum(opens, closes) + wick[0], "low": np.minimum(opens, closes) - wick[1], "close": closes},
                        index=pd.to_datetime(when, unit="s", utc=True))


M1 = one_minute(random_walk(420, seed=11))
BARS = to_m5(M1)
CUT = pd.Timestamp("2025-01-06 15:35", tz="UTC")
D5 = prepare(BARS, 300)
M = minutes(M1)


def test_no_lookahead():
    early = prepare(BARS[BARS.index < CUT], 300).iloc[:-1]
    n = len(early)
    for k in [e for e in ENTRIES if e != "random"] + ["way", "trail", "zone", "below", "above"]:
        assert np.allclose(D5[k].to_numpy()[:n].astype(float), early[k].to_numpy().astype(float), equal_nan=True), k
    assert all((early[k] != 0).sum() > 5 for k in ENTRIES)


@pytest.mark.parametrize("exit_", EXITS + ("wide",))
def test_trades_follow_the_rules(exit_):
    for entry in ENTRIES:
        x = simulate(M, D5, entry, exit_, 300)
        assert len(x) > 5 and x.groupby("day").size().max() <= 4
        assert (x.entry_time.to_numpy()[1:] > x.exit_time.to_numpy()[:-1]).all()
        assert (x[~x.why.isin(["stop loss", "moved stop"])].held >= 60).all()
        at = (M["t"][np.searchsorted(M["utc"], x.entry_time)] % 86400) // 60
        out = (M["t"][np.searchsorted(M["utc"], x.exit_time)] % 86400) // 60
        assert ((at >= OPEN) & (at <= SHUT + 5)).all() and (out < FLAT).all()
        gain = (x.exit - x.entry) * x.side / x.R
        assert np.allclose(gain[x.why == "target"], 2.0 if exit_ == "wide" else 1.5)
        assert (gain[x.why == "stop loss"] <= -1 + 1e-9).all()
        if len(x) > 100:                                     # a random walk has nothing to find
            assert abs(gain.mean() / gain.std() * len(x) ** 0.5) < 3.5
            assert rate(x, "just")["avg_r"] > rate(x, "bright")["avg_r"] > rate(x, "double")["avg_r"]


def test_structure_turns_only():
    c = np.r_[np.arange(100, 120), np.arange(120, 100, -1), np.arange(100, 140), np.arange(140, 90, -1), np.arange(90, 150)].astype(float)
    s = structure(c + 0.5, c - 0.5, c, 3)
    turns = s[s != 0]
    assert len(turns) >= 2 and (turns[1:] == -turns[:-1]).all()
