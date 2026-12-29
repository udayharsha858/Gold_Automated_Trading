"""The trend dip bot's own source in the simulated MT5, against goldbot/luxlayout.py and goldbot/bias.py."""
import numpy as np
import pandas as pd
import pytest

from goldbot.bias import signs
from goldbot.luxlayout import simulate
from test_confluence import BARS, M
from test_mt5 import SCALP, build, pytestmark  # noqa: F401
from test_mt5_scalp import FIRST, minutes_file, run  # noqa: F401


@pytest.mark.parametrize("seconds", (300, 900))
def test_same_trades_as_python(minutes_file, tmp_path, seconds):
    exe = build(tmp_path, SCALP[1], InpDailyProfit="0", InpDailyLoss="50", InpTotalLoss="99")
    env = {"NOTES": "1", **({"M15": "1"} if seconds == 900 else {})}
    code, deals, _ = run(exe, minutes_file, names=["time", "exit", "side", "price", "lots", "pnl", "note"], **env)
    d = signs(BARS, seconds)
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


def test_locks(minutes_file, tmp_path):
    exe = build(tmp_path, SCALP[1])
    assert run(exe, minutes_file, demo=0, tester=0)[0] == 1                          # real account
    assert run(exe, minutes_file, 1, 0, 1e6, "auto_off")[:2] == (0, None)            # auto starts OFF, signals only
    assert run(exe, minutes_file, COMPANY="BrightFunded")[:2] == (0, None)           # prop account: never trades
    assert run(exe, minutes_file, balance=300)[1] is None                            # too small for 0.01 lot at 0.25%


def test_limits(minutes_file, tmp_path):
    x = run(build(tmp_path, SCALP[1], InpTotalLoss="0.6", InpPerDay="1"), minutes_file)[1]
    assert (1e7 + x.pnl.cumsum()).min() >= 1e7 * 0.993
    assert x[x.exit == 0].groupby(x.time // 86400).size().max() == 1
