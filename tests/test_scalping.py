import numpy as np
import pandas as pd
import pytest

from goldbot.scalping import IDEAS, prepare, score, score_days, simulate
from test_goldbot import random_walk

BARS = random_walk(420, seed=11)
CUT = pd.Timestamp("2025-01-06 15:35", tz="UTC")


@pytest.mark.parametrize("idea", IDEAS)
def test_no_lookahead(idea):
    a = simulate(BARS, prepare(BARS, "15min"), "15min", idea)
    part = BARS[BARS.index < CUT]
    b = simulate(part, prepare(part, "15min"), "15min", idea)
    done = b[b.exit_time < CUT - pd.Timedelta(hours=1)]
    if idea != "spike_fade":      # random prices have no spikes
        assert len(done) > 10
    pd.testing.assert_frame_equal(a.iloc[:len(done)].reset_index(drop=True), done.reset_index(drop=True), check_dtype=False)


def test_no_edge_in_noise():
    for seed in (1, 2):
        bars = random_walk(420, seed=seed)
        d = prepare(bars, "5min")
        for idea in IDEAS:
            t = simulate(bars, d, "5min", idea)
            if len(t) > 100:
                assert abs(score(t, 0)["t"]) < 3.5, idea


def test_trades_are_well_formed():
    for idea in IDEAS:
        t = simulate(BARS, prepare(BARS, "5min"), "5min", idea)
        assert (t.risk > 0).all() and (t.exit_time >= t.entry_time).all()
        assert (t.entry_time.iloc[1:].to_numpy() > t.exit_time.iloc[:-1].to_numpy()).all()
        day = lambda s: (s.dt.tz_convert("America/New_York") + pd.Timedelta(hours=7)).dt.date
        assert (day(t.entry_time) == day(t.exit_time)).all()


def test_costs_only_make_it_worse():
    t = simulate(BARS, prepare(BARS, "5min"), "5min", "momentum")
    s = [score(t, f)["avg_r"] for f in (0, 1, 2)]
    assert s[0] > s[1] > s[2]


def test_daily_cap_limits_the_day():
    t = simulate(BARS, prepare(BARS, "15min"), "15min", "momentum")
    off, on = score_days(t, 0, loss=1, factor=0), score_days(t, 0.004, loss=1, factor=0)
    assert on["capped"] > 5 and off["capped"] == 0
    assert off["return"] == pytest.approx(score(t, 0)["return"], abs=0.1)    # no rules: same as the plain score
    one = t.iloc[:1].assign(best=100.0)
    assert score_days(one, 0.004, factor=0)["return"] == pytest.approx(0.4)
