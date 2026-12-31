"""The trend dip bot's own source in the simulated MT5, against goldbot/luxlayout.py and goldbot/bias.py."""
import numpy as np
import pandas as pd
import pytest

from goldbot.bias import signs
from goldbot.luxlayout import simulate
from goldbot.spread_stop import cheap
from test_confluence import BARS, M
from test_mt5 import SCALP, build, pytestmark  # noqa: F401
from test_mt5_scalp import FIRST, minutes_file, run  # noqa: F401


@pytest.mark.parametrize("seconds,limit", ((300, 0), (900, 0), (300, 6.3)))
def test_same_trades_as_python(minutes_file, tmp_path, seconds, limit):
    exe = build(tmp_path, SCALP[1], InpDailyProfit="0", InpDailyLimit="0", InpTotalLimit="0", InpAllSignals="false", InpMaxCost=str(limit))
    env = {"NOTES": "1", **({"M15": "1"} if seconds == 900 else {})}
    code, deals, _ = run(exe, minutes_file, names=["time", "exit", "side", "price", "lots", "pnl", "note"], **env)
    d = signs(BARS, seconds)
    if limit:
        every = (d.dip != 0).sum()
        d = cheap(d, "dip", d.R, 0.28, limit / 100)                                  # the simulated spread is 0
        assert 0.2 * every < (d.dip != 0).sum() < 0.8 * every
    py = simulate(M, d, "dip", "move")
    at = M["t"][np.searchsorted(M["utc"], py.entry_time)]
    py = py[at >= FIRST].assign(t=at[at >= FIRST])
    a, b = deals[deals.exit == 0].reset_index(), deals[deals.exit == 1].reset_index()
    both = py.merge(pd.DataFrame({"t": a.time, "bot": a.price, "bot_side": a.side, "bot_out": b.price.reindex(a.index), "note": a.note}), on="t")
    assert code == 0 and len(py) > 20 and len(both) >= 0.95 * max(len(py), len(a))
    assert (both.side == both.bot_side).all() and (both.entry - both.bot).abs().max() < 0.01
    assert ((both.exit - both.bot_out).abs() < 0.1 * both.R).mean() > 0.95
    end = d.end.to_numpy()
    for t, side, note in zip(both.t, both.side, both.note):
        i = int(np.searchsorted(end, t, side="right")) - 1
        seen = [word for word, k in (("sweep", "eq_sweep"), ("choch", "choch"), ("line", "line")) if (d[k].to_numpy()[i - 23:i + 1] == side).any()]
        assert note == "dip: " + (" ".join(seen) or "none")


def test_other_signals_do_not_touch_the_trend_trades(minutes_file, tmp_path):
    off, on = ({**dict(InpDailyProfit="0", InpDailyLimit="0", InpTotalLimit="0", InpMaxCost="0", InpOneTrade="false"), "InpAllSignals": v} for v in ("false", "true"))
    names = ["time", "exit", "side", "price", "lots", "pnl", "note"]
    (tmp_path / "off").mkdir(), (tmp_path / "on").mkdir()
    a = run(build(tmp_path / "off", SCALP[1], **off), minutes_file, names=names, NOTES="1")[1]
    b = run(build(tmp_path / "on", SCALP[1], **on), minutes_file, names=names, NOTES="1")[1]
    d = signs(BARS, 300)
    d["other"] = np.where(d.lux != d.way, d.lux, 0)
    py = simulate(M, d, "other", "move")
    at = M["t"][np.searchsorted(M["utc"], py.entry_time)]
    b = b[b.exit == 0]
    first, second = b[b.note.str.startswith("dip:")], b[b.note.str.startswith("other:")]
    assert list(first.time) == list(a[a.exit == 0].time) and list(first.price) == list(a[a.exit == 0].price)
    both = pd.DataFrame({"t": at[at >= FIRST], "side": py.side[at >= FIRST], "entry": py.entry[at >= FIRST]}).merge(second, left_on="t", right_on="time")
    assert len(second) > 40 and len(both) >= 0.95 * max(len(second), (at >= FIRST).sum())
    assert (both.side_x == both.side_y).all() and (both.entry - both.price).abs().max() < 0.01
    alone = run(tmp_path / "on" / "sim", minutes_file, names=names, NOTES="1", NETTING="1")[1]
    assert alone[alone.exit == 0].note.str.startswith("dip:").all()                  # a netting account cannot hold both


def test_locks(minutes_file, tmp_path):
    exe = build(tmp_path, SCALP[1])
    off = tmp_path / "off"
    off.mkdir()
    off = build(off, SCALP[1], InpAutoAtStart="false")
    assert run(exe, minutes_file, demo=0, tester=0)[0] == 1                          # real account
    assert run(off, minutes_file, 1, 0, 1e6, "auto_off")[:2] == (0, None)            # with auto OFF, signals only
    assert run(exe, minutes_file, COMPANY="BrightFunded")[:2] == (0, None)           # prop account: never trades
    assert run(exe, minutes_file, balance=150)[1] is None                            # too small for 0.01 lot at 0.5%


def test_limits(minutes_file, tmp_path):
    x = run(build(tmp_path, SCALP[1], InpTotalLimit="0.8", InpPerDay="1", InpAllSignals="false", InpMaxCost="0"), minutes_file)[1]
    assert (1e7 + x.pnl.cumsum()).min() >= 1e7 * 0.993
    assert x[x.exit == 0].groupby(x.time // 86400).size().max() == 1


def test_record_file(minutes_file, tmp_path):
    env = {"RECORD": str(tmp_path / "record.csv")}
    deals = run(build(tmp_path, SCALP[1], InpAutoAtStart="true", InpTotalLimit="0", InpAllSignals="true", InpMaxCost="0"), minutes_file, 1, 0, **env)[1]
    x, ends = pd.read_csv(env["RECORD"]), deals[deals.exit == 1].reset_index()
    assert len(ends) - 1 <= len(x) <= len(ends) and len(x) > 10
    assert np.allclose(x["Result with costs"], ends.pnl[:len(x)], atol=0.01) and (x.Side == ends.side[:len(x)].map({1: "BUY", -1: "SELL"})).all()
    assert set(x.Rule) == {"Trend", "Other"}
    assert x["Why it closed"].notna().all() and x["Why it closed"].nunique() > 1


def test_loss_limit_counts_both_rules(minutes_file, tmp_path):
    x = run(build(tmp_path, SCALP[1], InpTotalLimit="0.8", InpAllSignals="true", InpOneTrade="false", InpMaxCost="0"), minutes_file)[1]
    assert (1e7 + x.pnl.cumsum()).min() >= 1e7 * 0.993                               # also with two trades open at once


def test_skip_uses_the_broker_spread(minutes_file, tmp_path):
    exe = build(tmp_path, SCALP[1])                                                  # skip is on by default
    trades = [run(exe, minutes_file, spread=x)[1] for x in ("0", "0.17", "0.9")]     # $0.45 is 8% of a $5.60 stop, $1.18 of $14.75
    assert len(trades[0]) > len(trades[1]) > 0 and trades[2] is None
