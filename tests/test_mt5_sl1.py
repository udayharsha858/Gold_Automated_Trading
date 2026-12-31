"""The SL1 bot's own source in the simulated MT5, against goldbot/levels.py."""
import numpy as np
import pandas as pd
import pytest

from goldbot.levels_filter import lines, simulate
from goldbot.luxlayout import features
from goldbot.no_against import without
from goldbot.spread_stop import cheap
from test_confluence import BARS, M
from test_mt5 import SCALP, build, pytestmark  # noqa: F401
from test_mt5_scalp import FIRST, minutes_file, run  # noqa: F401

OPEN = {"InpDailyProfit": "0", "InpDailyLimit": "0", "InpTotalLimit": "0"}


@pytest.mark.parametrize("entry,limit", (("di", 0), ("plain", 0), ("plain", 2.7), ("trend", 0), ("half", 0)))
def test_same_trades_as_python(minutes_file, tmp_path, entry, limit):
    code, deals, _ = run(build(tmp_path, SCALP[2], **OPEN, InpUseDi="false" if entry == "plain" else "true", InpAgainst={"trend": "AGAINST_SKIP", "half": "AGAINST_HALF"}.get(entry, "AGAINST_FULL"), InpMaxCost=str(limit)), minutes_file, names=["time", "exit", "side", "price", "lots", "pnl", "note"], M15="1", NOTES="1")
    d = lines(features(BARS, 900), level=25)
    if entry == "trend":
        d, entry = without(d, "while it waits"), "di"
    half, entry = entry == "half", "di" if entry == "half" else entry
    if limit:
        every = (d.lux != 0).sum()
        d = cheap(d, "lux", 1.1 * d.R, 0.28, limit / 100)                            # the simulated spread is 0
        assert 0.2 * every < (d.lux != 0).sum() < 0.8 * every
    py = simulate(M, d, entry, "tp2")
    at = M["t"][np.searchsorted(M["utc"], py.entry_time)]
    py = py[at >= FIRST].assign(t=at[at >= FIRST])
    a, b = deals[deals.exit == 0].reset_index(), deals[deals.exit == 1].reset_index()
    both = py.merge(pd.DataFrame({"t": a.time, "bot": a.price, "bot_side": a.side, "bot_out": b.price.reindex(a.index), "lots": a.lots, "held_bot": b.time.reindex(a.index) - a.time,
                                  "note": a.note}), on="t")
    assert code == 0 and len(py) > (20 if entry == "plain" else 5) and len(both) >= 0.95 * max(len(py), len(a))
    assert (both.side == both.bot_side).all() and (both.entry - both.bot).abs().max() < 0.01
    assert ((both.exit - both.bot_out).abs() < 0.05 * both.R).mean() > 0.95
    assert (both.held_bot[(both.bot_out - both.bot) * both.bot_side > 0] >= 60).all()
    assert a.note.isin(["sl1: with", "sl1: against", "sl1: unclear"]).all() and a.note.nunique() >= 2
    way = d.way.to_numpy()[np.searchsorted(d.end, both.t, side="right") - 1]
    before = 1e7 + np.array([b.pnl[b.time <= t].sum() for t in both.t])               # each full stop costs 0.5%, or half of it against the trend at the fill
    risk, turned = 100 * both.lots * 100 * (both.R + 0.28) / before, way == -both.side
    assert np.allclose(risk, np.where(half & turned, 0.25, 0.5), rtol=0.03) and (not half or 3 < turned.sum() < len(both) - 3)
    if "trend" in d:
        assert (way != -both.side).all() and not (a.note == "sl1: against").any()       # no trade against the trend at its entry


def test_locks(minutes_file, tmp_path):
    exe = build(tmp_path, SCALP[2])
    off = tmp_path / "off"
    off.mkdir()
    off = build(off, SCALP[2], InpAutoAtStart="false")
    assert run(exe, minutes_file, M15="1", demo=0, tester=0)[0] == 1                 # real account
    assert run(exe, minutes_file, NETTING="1", M15="1")[0] == 1                      # trades of two bots would mix
    assert run(exe, minutes_file)[0] == 1                                            # 5m chart
    assert run(off, minutes_file, 1, 0, 1e6, "auto_off", M15="1")[:2] == (0, None)   # with auto OFF, signals only
    assert run(exe, minutes_file, COMPANY="BrightFunded", M15="1")[:2] == (0, None)  # prop account: never trades
    assert run(exe, minutes_file, balance=150, M15="1")[1] is None                   # too small for 0.01 lot at 0.5%


def test_limits(minutes_file, tmp_path):
    every = run(build(tmp_path, SCALP[2], **OPEN, InpUseDi="false", InpAgainst="AGAINST_FULL", InpMaxCost="0"), minutes_file, M15="1")[1]
    x = run(build(tmp_path, SCALP[2], InpTotalLimit="0.8", InpUseDi="false", InpAgainst="AGAINST_FULL", InpMaxCost="0"), minutes_file, M15="1")[1]
    assert (1e7 + x.pnl.cumsum()).min() >= 1e7 * 0.993 and len(x) < len(every)
    risk = -every[every.exit == 1].pnl.min() / 1e7
    assert 0.003 < risk < 0.008                                                      # about 0.5% for a full stop


def test_with_trend_only(minutes_file, tmp_path):
    x = run(build(tmp_path, SCALP[2], InpWithTrend="true", InpUseDi="false", InpAgainst="AGAINST_FULL", InpMaxCost="0"), minutes_file, names=["time", "exit", "side", "price", "lots", "pnl", "note"], M15="1", NOTES="1")[1]
    assert (x[x.exit == 0].note == "sl1: with").all() and len(x) > 4


def test_record_file(minutes_file, tmp_path):
    env = {"RECORD": str(tmp_path / "record.csv"), "M15": "1"}
    deals = run(build(tmp_path, SCALP[2], InpAutoAtStart="true", InpTotalLimit="0", InpUseDi="false", InpAgainst="AGAINST_FULL", InpMaxCost="0"), minutes_file, 1, 0, **env)[1]
    x, ends = pd.read_csv(env["RECORD"]), deals[deals.exit == 1].reset_index()
    assert len(ends) - 1 <= len(x) <= len(ends) and len(x) > 10
    assert np.allclose(x["Result with costs"], ends.pnl[:len(x)], atol=0.01) and (x.Side == ends.side[:len(x)].map({1: "BUY", -1: "SELL"})).all()
    assert x["Why it closed"].notna().all() and x["Why it closed"].nunique() > 1


def test_one_trade_for_each_signal(tmp_path):
    """A spike that fills the order and hits the stop within one minute must not lead to a second trade."""
    x = pd.DataFrame({k: M[k] for k in ("t", "open", "high", "low", "close")})
    x.loc[7::600, "low"] -= 30
    x.loc[307::600, "high"] += 30
    x.to_csv(tmp_path / "spikes.csv", header=False, index=False)
    deals = run(build(tmp_path, SCALP[2], **OPEN, InpUseDi="false", InpAgainst="AGAINST_FULL", InpMaxCost="0"), tmp_path / "spikes.csv", M15="1")[1]
    opened, closed = (deals[deals.exit == k].time.to_numpy() for k in (0, 1))
    assert (opened[:len(closed)] == closed).sum() > 5                                # the case happens
    assert np.diff(opened // 900).min() >= 1                                         # and never gives two trades from one 15m candle


def test_skip_uses_the_broker_spread(minutes_file, tmp_path):
    exe = build(tmp_path, SCALP[2], InpUseDi="false", InpAgainst="AGAINST_FULL")                                # skip is on by default
    trades = [run(exe, minutes_file, spread=x, M15="1")[1] for x in ("0", "0.55", "1.5")]     # $0.83 is 8% of a $10.40 stop, $1.78 of $22.25
    assert len(trades[0]) > len(trades[1]) > 0 and trades[2] is None
