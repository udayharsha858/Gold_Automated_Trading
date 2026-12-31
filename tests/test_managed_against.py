"""The managed exits: only trades against the trend change, only on finished candles, and results by hand."""
import numpy as np
import pandas as pd

from goldbot.confluence import confirmed, results
from goldbot.levels_filter import COLUMNS, lines, simulate
from goldbot.luxlayout import COLUMNS as FIVE, features, simulate as five_simulate
from goldbot.managed_against import Follower, Manager, alone, five_alone, path, trend_power, worse
from test_confluence import BARS, M

D = lines(features(BARS, 900), level=25)
STRONG = confirmed(BARS, D.end.to_numpy())[1]


POWER = trend_power(BARS, D.end.to_numpy())


def trades(version, strong=STRONG):
    one = Manager(M, D, strong, version, POWER)
    return one.add(alone(M, D, one)).set_index("signal", drop=False)


NOW = trades("v1.30")


def test_unchanged_rule():
    pd.testing.assert_frame_equal(NOW[COLUMNS].reset_index(drop=True), simulate(M, D, "di", "tp2"))
    np.testing.assert_allclose(NOW.r, results(NOW, "bright")[0])
    half = trades("half risk")
    np.testing.assert_allclose(half.r, np.where(half.trend == -1, 0.5, 1) * NOW.r)


def test_only_trades_against_the_trend_change():
    for version in ("cut", "half", "full rule", "1:1 only", "movement only"):
        x = NOW.join(trades(version, np.ones(len(D), bool)), rsuffix="_new", how="inner")
        same = x[x.trend != -1]
        assert len(same) and (same.exit == same.exit_new).all() and np.allclose(same.r, same.r_new)
        assert (x.r[x.trend == -1] != x.r_new[x.trend == -1]).any() and (x.exit_time_new <= x.exit_time).all()


def test_cut_and_half_at_the_same_candle():
    strong = np.ones(len(D), bool)
    cut, half = trades("cut", strong), trades("half", strong)
    x = cut.join(half, rsuffix="_half", how="inner")
    x = x[x.part_time_half > 0]
    assert len(x) and (x.part_time_half == x.exit_time).all() and np.allclose(x.part_r_half, x.r)
    end, close, way = (D[k].to_numpy() for k in ("end", "close", "way"))
    for y in x.itertuples():
        t = M["t"][np.searchsorted(M["utc"], y.exit_time)]
        k = np.searchsorted(end, t, side="right")                                    # the candle that ends after this minute
        assert (close[k] - close[k - 4]) * y.side < 0 and way[k] == -y.side and end[k - 4] > M["t"][np.searchsorted(M["utc"], y.entry_time)]


def test_one_to_one():
    x = trades("1:1 only")
    hit = x[(x.trend == -1) & (np.abs((x.exit - x.entry) * x.side - x.R) < 1e-9)]
    assert len(hit) and (hit.r < 1).all() and (hit.r > 0.8).all()


def test_path_ends_at_the_result():
    x = trades("half", np.ones(len(D), bool)).reset_index(drop=True)
    rows, _ = path(BARS, x)
    last = {r[1]: r[5] for r in rows if r[7]}
    np.testing.assert_allclose([last[k] for k in sorted(last)], x.r)


def test_from_the_start():
    x = NOW.join(trades("from start"), rsuffix="_new", how="inner")
    x = x[x.trend == -1]
    end, way, r = (D[k].to_numpy() for k in ("end", "way", "rsi"))
    minute = lambda v: M["t"][np.searchsorted(M["utc"], v)]
    changed = 0
    for y in x.itertuples():
        start = int(np.searchsorted(end, minute(y.entry_time), side="right"))
        says = lambda k: (r[k] - r[start]) * y.side < 0 and way[k] == -y.side and POWER[k] >= POWER[start]
        last = int(np.searchsorted(end, minute(y.exit_time_new), side="right"))
        cut = y.exit_new != y.exit
        changed += cut
        assert not any(says(k) for k in range(start + 1, last)) and (says(last) or not cut)
    assert changed


def test_worse_by_hand():
    rsi, power = np.array([60.0, 55, 65, 55, 55]), np.array([30.0, 30, 20, 20, 31])
    k = np.arange(1, 5)
    ones = np.ones(5, int)
    assert worse(rsi, ones, power, 0, k, 1).tolist() == [False, False, True, False]                    # a buy with the trend: ADX must fall
    assert worse(100 - rsi, ones, power, 0, k, -1).tolist() == [True, False, False, True]              # a sell against it: ADX must hold
    assert worse(rsi, np.array([0, 0, 1, 1, -1]), power, 0, k, 1).tolist() == [False, False, False, True]   # unclear: the trend must turn against it


def test_five_minute_exits():
    d = features(BARS, 300)
    power = trend_power(BARS, d.end.to_numpy())
    now = five_alone(M, d, None)
    pd.testing.assert_frame_equal(now[FIVE], five_simulate(M, d, "dip", "move"))
    added, instead = (five_alone(M, d, Follower(M, d, power, v)) for v in ("5m added", "5m instead"))
    x = now.merge(added, on="entry_time", suffixes=("", "_new"))
    assert (x.exit_time_new <= x.exit_time).all() and (x.why_new == "managed").any()
    assert not (instead.why == "movement weak").any() and (instead.why == "managed").any()
