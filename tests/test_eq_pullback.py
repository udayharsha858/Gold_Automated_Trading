import numpy as np

from goldbot.confluence import equal_sweep, structure
from goldbot.eq_pullback import equal_lows, simulate, touches, turns
from goldbot.luxlayout import features
from goldbot.movement import true_range
from goldbot.points import minutes
from test_confluence import BARS, CUT

D, M = features(BARS, 300), minutes(BARS)
D["volume"] = np.random.default_rng(2).random(len(D))


def test_same_signs_as_before():
    h, l, c = (D[k].to_numpy() for k in ("high", "low", "close"))
    way = structure(h, l, c)
    assert [(i, s) for i, s, _ in turns(h, l, c)] == [(i, way[i]) for i in np.flatnonzero(way)]
    atr = true_range(D.high, D.low, D.close).rolling(14).mean().to_numpy()
    swept = equal_lows(l, atr)[1] == np.arange(len(l))
    assert set(np.flatnonzero(equal_sweep(l, c, atr))) <= set(np.flatnonzero(swept))


def test_no_lookahead():
    cut = BARS[BARS.index < CUT]
    d, m = features(cut, 300).iloc[:-1], minutes(cut)
    d["volume"] = D.volume.to_numpy()[:len(d)]
    end = d.end.iloc[-1]
    for setup in ("choch", "eq", "swept"):
        whole, early = (touches(a, b, setup, 0.5, False) for a, b in ((M, D), (m, d)))
        keep = lambda v, x: [r[:5] + r[7:] for r in v if x["t"][r[0]] < end - 86400]
        assert whole and keep(whole, M) == keep(early, m)


def test_setups_nest_and_prices_make_sense():
    keys = {k: {v[0] for v in touches(M, D, k, 0.5, False)} for k in ("choch", "eq", "swept")}
    assert keys["swept"] <= keys["eq"] <= keys["choch"]
    found = touches(M, D, "choch", 0.618, False)
    assert all(stop < p < goal for _, _, p, stop, goal, *_ in found)
    x = simulate(M, found, skip=False)
    assert len(x) and (x.entry_time.to_numpy()[1:] > x.exit_time.to_numpy()[:-1]).all()
    assert (((x.exit - x.entry) * x.side)[x.why == "target"] > 0).all()
    assert (((x.exit - x.entry) * x.side)[x.why == "stop"] < 0).all()
    assert len(simulate(M, found, skip=False, volume=True)) < len(x)
