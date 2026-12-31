"""No new trade while any gold trade is open: each bot next to the other one's trades, against goldbot/one_trade.py."""
import numpy as np
import pandas as pd

from goldbot import one_trade
from goldbot.levels_filter import lines
from goldbot.luxlayout import features
from test_confluence import BARS, M
from test_mt5 import SCALP, build, pytestmark  # noqa: F401
from test_mt5_scalp import FIRST, minutes_file, run  # noqa: F401

OPEN = {"InpDailyProfit": "0", "InpDailyLimit": "0", "InpTotalLimit": "0", "InpMaxCost": "0"}
NAMES = ["time", "exit", "side", "price", "lots", "pnl", "note"]
A, B = one_trade.together(M, features(BARS, 300), lines(features(BARS, 900), level=25))
A0, B0 = one_trade.together(M, features(BARS, 300), lines(features(BARS, 900), level=25), rule=False)


def minutes(x, later):
    """The bot sees another trade from its first minute (market order) or the next one (limit order) until the minute after its exit."""
    first, last = (np.searchsorted(M["utc"], x[k]) for k in ("entry_time", "exit_time"))
    keep = first + later <= last
    return M["t"][first[keep] + later], M["t"][np.minimum(last[keep] + 1, len(M["t"]) - 1)]


def beside(path, x, later):
    opened, closed = minutes(x, later)
    path.write_text("".join(f"{t},{w}\n" for t, w in sorted([*((t, 1) for t in opened if t >= FIRST), *((t, -1) for t in closed if t >= FIRST)]) ))
    return str(path)


def same(py, deals, note):
    at = M["t"][np.searchsorted(M["utc"], py.entry_time)]
    py, bot = set(at[at >= FIRST]), set(deals[(deals.exit == 0) & deals.note.str.startswith(note)].time)
    return len(py & bot) / max(len(py), len(bot)), len(py)


def test_trend_bot_waits_for_the_sl1_trade(minutes_file, tmp_path):
    exe = build(tmp_path, SCALP[1], **OPEN)
    deals = run(exe, minutes_file, names=NAMES, NOTES="1", OTHER=beside(tmp_path / "other", B, 1))[1]
    share, count = same(A, deals, "dip:")
    assert share > 0.95 and 20 < count < len(A0) and same(A0, deals, "dip:")[0] < 0.95


def test_sl1_bot_waits_for_the_trend_trade(minutes_file, tmp_path):
    other = beside(tmp_path / "other", A, 0)
    (tmp_path / "off").mkdir()
    on = run(build(tmp_path, SCALP[2], **OPEN, InpSkipAgainst="false"), minutes_file, names=NAMES, NOTES="1", M15="1", OTHER=other)[1]
    off = run(build(tmp_path / "off", SCALP[2], **OPEN, InpOneTrade="false", InpSkipAgainst="false"), minutes_file, names=NAMES, NOTES="1", M15="1", OTHER=other)[1]
    assert same(B, on, "sl1:")[0] > 0.93 and same(B0, off, "sl1:")[0] > 0.95
    first, last = minutes(A, 0)
    taken = on[(on.exit == 0) & on.note.str.startswith("sl1:")].time.to_numpy()
    k = np.searchsorted(first, taken, side="right") - 1
    assert (taken < last[k]).any()                                                   # an order that waited already may still fill


def test_waiting_order_survives_a_restart(minutes_file, tmp_path):
    exe = build(tmp_path, SCALP[2], **OPEN, InpUseDi="false", InpSkipAgainst="false")
    a, b = (run(exe, minutes_file, 1, 0, names=NAMES, NOTES="1", M15="1", **more)[1] for more in ({}, {"RESTART": "1"}))
    a, b = (set(x[x.exit == 0].time) for x in (a, b))
    assert len(a) > 20 and len(a & b) >= 0.95 * max(len(a), len(b))
