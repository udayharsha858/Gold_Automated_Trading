"""The scalping bot's own source in the simulated MT5, against goldbot/confluence.py."""
import io
import os
import subprocess

import numpy as np
import pandas as pd
import pytest

from goldbot.confluence import prepare, simulate
from test_confluence import BARS, D5, M
from test_mt5 import SCALP, build, pytestmark  # noqa: F401

FIRST = int(pd.Timestamp("2024-06-03").timestamp())


@pytest.fixture(scope="module")
def minutes_file(tmp_path_factory):
    path = tmp_path_factory.mktemp("scalp") / "m1.csv"
    pd.DataFrame({k: M[k] for k in ("t", "open", "high", "low", "close")}).to_csv(path, header=False, index=False)
    return path


def run(exe, path, demo=1, tester=1, balance=1e7, *extra, names=("time", "exit", "side", "price", "lots", "pnl"), spread="0", **env):
    r = subprocess.run([exe, path, "none", spread, str(demo), str(tester), str(balance), str(FIRST), *extra], capture_output=True, text=True,
                       env={**os.environ, **env})
    x = pd.read_csv(io.StringIO(r.stdout), header=None, names=list(names)) if r.stdout else None
    return r.returncode, x, r.stderr


@pytest.mark.parametrize("seconds", (300, 900))
def test_same_trades_as_python(minutes_file, tmp_path, seconds):
    exe = build(tmp_path, SCALP[0], InpDailyProfit="0", InpDailyLoss="50", InpTotalLoss="99")
    code, deals, _ = run(exe, minutes_file, **({"M15": "1"} if seconds == 900 else {}))
    py = simulate(M, D5 if seconds == 300 else prepare(BARS, seconds), "strong_break", "wide", seconds)
    at = M["t"][np.searchsorted(M["utc"], py.entry_time)]
    py = py[at >= FIRST].assign(t=at[at >= FIRST])
    a, b = deals[deals.exit == 0].reset_index(), deals[deals.exit == 1].reset_index()
    both = py.merge(pd.DataFrame({"t": a.time, "bot": a.price, "bot_side": a.side, "bot_out": b.price.reindex(a.index), "held_bot": b.time.reindex(a.index) - a.time}), on="t")
    assert code == 0 and len(py) > 20 and len(both) >= 0.95 * max(len(py), len(a))
    assert (both.side == both.bot_side).all() and (both.entry - both.bot).abs().max() < 0.01
    assert ((both.exit - both.bot_out).abs() < 0.05 * both.R).mean() > 0.95
    won = (both.bot_out - both.bot) * both.bot_side > 0
    assert (both.held_bot[won] >= 60).all()


def test_locks(minutes_file, tmp_path):
    exe = build(tmp_path, SCALP[0])
    assert run(exe, minutes_file, demo=0, tester=0)[0] == 1                          # real account
    assert run(exe, minutes_file, 1, 0, 1e6, "auto_off")[:2] == (0, None)            # auto starts OFF, signals only
    assert run(exe, minutes_file, COMPANY="BrightFunded")[:2] == (0, None)           # prop account: never trades
    assert run(exe, minutes_file, balance=500)[1] is None                            # too small for 0.01 lot at 0.25%


def test_total_loss_stop(minutes_file, tmp_path):
    exe = build(tmp_path, SCALP[0], InpTotalLoss="0.6")
    balance = 1e7 + run(exe, minutes_file)[1].pnl.cumsum()
    assert balance.min() >= 1e7 * 0.993
