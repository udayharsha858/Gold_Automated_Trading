"""Run the MT5 bot's own source in a small simulated MT5 and compare it with goldbot/trend.py."""
import io
import re
import shutil
import subprocess
from pathlib import Path

import pandas as pd
import pytest

from goldbot.config import CostConfig
from goldbot.trend import TrendConfig, daily_bars, run_trend
from test_goldbot import random_walk

ROOT = Path(__file__).parent.parent
SIM = ROOT / "tests/mt5_sim"
pytestmark = pytest.mark.skipif(not shutil.which("g++"), reason="needs g++")


def build(folder: Path, **inputs) -> Path:
    src = (ROOT / "mt5/GoldTrendDemo.mq5").read_text()
    for name, value in inputs.items():
        src, n = re.subn(rf"(\b{name}\s*=\s*)[^;]+;", rf"\g<1>{value};", src, count=1)
        assert n == 1
    src = re.sub(r"^input |^#property.*$", "", src, flags=re.M).replace("MqlRates d[];", "std::vector<MqlRates> d;")
    protos = re.findall(r"^((?:void|bool|int|double|ulong) \w+\([^)]*\))\s*\{", src, flags=re.M)
    (folder / "bot.inc").write_text(";\n".join(protos) + ";\n" + src)
    exe = folder / "sim"
    subprocess.run(["g++", "-std=c++17", "-O1", "-I", folder, "-I", SIM, SIM / "sim.cpp", "-o", exe], check=True)
    return exe


@pytest.fixture(scope="module")
def market(tmp_path_factory):
    folder = tmp_path_factory.mktemp("mt5")
    bars = random_walk(900, seed=5)
    d, _ = daily_bars(bars)
    server = bars.index.tz_convert("America/New_York").tz_localize(None) + pd.Timedelta(hours=7)
    bars.set_axis(server.as_unit("s").asi8).to_csv(folder / "bars.csv", header=False)
    d.set_axis(d.index.as_unit("s").asi8).to_csv(folder / "days.csv", header=False)
    return folder, bars


def simulate(exe, folder, demo=1, tester=1, balance=1e6, *extra):
    first = int(pd.Timestamp("2025-01-01").timestamp())
    r = subprocess.run([exe, folder / "bars.csv", folder / "days.csv", "0", str(demo), str(tester), str(balance),
                        str(first), *extra], capture_output=True, text=True)
    return r.returncode, pd.read_csv(io.StringIO(r.stdout), header=None,
                                     names=["time", "exit", "side", "price", "lots", "pnl"]) if r.stdout else None


def test_same_trades_as_python(market, tmp_path):
    folder, bars = market
    code, deals = simulate(build(tmp_path), folder)
    py, _, _ = run_trend(bars, TrendConfig(long_swap=0, short_swap=0), costs=CostConfig(0, 0), trade_from="2025-01-01")
    entries, exits = deals[deals.exit == 0].reset_index(), deals[deals.exit == 1].reset_index()
    assert code == 0 and len(py) > 15 and len(exits) == len(py)
    assert exits.side.tolist() == py.side.tolist()
    assert (entries.price[:len(py)] - py.entry).abs().max() < 0.02
    assert (exits.price - py.exit).abs().max() < 0.02
    assert exits.pnl.min() > -0.006 * 1e6 * 1.5


def test_refuses_real_account_and_starts_with_auto_off(market, tmp_path):
    exe = build(tmp_path)
    assert simulate(exe, market[0], demo=0, tester=0)[0] == 1
    assert simulate(exe, market[0], 1, 0, 1e6, "auto_off") == (0, None)


def test_small_account_places_nothing(market, tmp_path):
    assert simulate(build(tmp_path), market[0], balance=1000) == (0, None)


def test_drawdown_stop_ends_trading(market, tmp_path):
    folder, _ = market
    _, deals = simulate(build(tmp_path, InpMaxDrawdown="0.6"), folder)
    balance = 1e6 + deals.pnl.cumsum()
    hit = balance <= balance.cummax().clip(lower=1e6) * 0.994
    assert hit.any() and hit.idxmax() == len(deals) - 1   # nothing opened after the limit
