"""Run the MT5 bots' own source in a small simulated MT5 and compare it with goldbot/trend.py."""
import io
import re
import runpy
import shutil
import subprocess
from pathlib import Path

import pandas as pd
import pytest

from goldbot.config import CostConfig, RiskConfig
from goldbot.trend import TrendConfig, run_trend, signal_bars
from test_goldbot import random_walk

ROOT = Path(__file__).parent.parent
SIM = ROOT / "tests/mt5_sim"
pytestmark = pytest.mark.skipif(not shutil.which("g++"), reason="needs g++")


BOTS = {"1D": "GoldTrendDemo", "4h": "GoldTrendDemo4h"}
SCALP = ("GoldScalpDemo", "GoldScalpDipDemo", "GoldScalpSl1Demo")


def build(folder: Path, timeframe="1D", **inputs) -> Path:
    src = (ROOT / f"mt5/{BOTS.get(timeframe, timeframe)}.mq5").read_text()
    for name, value in inputs.items():
        src, n = re.subn(rf"(\b{name}\s*=\s*)[^;]+;", rf"\g<1>{value};", src, count=1)
        assert n == 1
    src = re.sub(r"^input group .*$", "", src, flags=re.M)
    src = re.sub(r"^input |^#property.*$", "", src, flags=re.M)
    src = re.sub(r"MqlRates (\w)\[\];", r"std::vector<MqlRates> \1;", src)
    src = re.sub(r"^( *)(MqlCalendarValue|datetime|string)( +)(\w+)\[\];", r"\1std::vector<\2> \4;", src, flags=re.M)
    src = src.replace("const MqlRates &d[]", "const std::vector<MqlRates> &d")
    struct = re.search(r"^struct ChartState.*?^  \};", src, flags=re.M | re.S)
    head = struct.group() if struct else ""
    src = src.replace(head, "")
    protos = re.findall(r"^((?:void|bool|int|double|ulong|string|datetime) \w+\([^)]*\))\s*\{", src, flags=re.M)
    (folder / "bot.inc").write_text(head + "\n" + ";\n".join(protos) + ";\n" + src)
    exe = folder / "sim"
    subprocess.run(["g++", "-std=c++17", "-O1", *(["-DSCALP"] if timeframe in SCALP else []), *(["-DLIMITS"] if "double TotalFloor" in src else []), "-I", folder, "-I", SIM, SIM / "sim.cpp", "-o", exe], check=True)
    return exe


@pytest.fixture(scope="module")
def market(tmp_path_factory):
    folder = tmp_path_factory.mktemp("mt5")
    bars = random_walk(900, seed=5)
    server = bars.index.tz_convert("America/New_York").tz_localize(None) + pd.Timedelta(hours=7)
    bars.set_axis(server.as_unit("s").asi8).to_csv(folder / "bars.csv", header=False)
    for timeframe in BOTS:
        d, _ = signal_bars(bars, timeframe)
        d.set_axis(d.index.as_unit("s").asi8).to_csv(folder / f"{timeframe}.csv", header=False)
    return folder, bars


def simulate(exe, folder, demo=1, tester=1, balance=1e6, *extra, timeframe="1D"):
    first = int(pd.Timestamp("2025-01-01").timestamp())
    r = subprocess.run([exe, folder / "bars.csv", folder / f"{timeframe}.csv", "0", str(demo), str(tester), str(balance),
                        str(first), *extra], capture_output=True, text=True)
    return r.returncode, pd.read_csv(io.StringIO(r.stdout), header=None,
                                     names=["time", "exit", "side", "price", "lots", "pnl"]) if r.stdout else None


@pytest.mark.parametrize("timeframe", BOTS)
def test_same_trades_as_python(market, tmp_path, timeframe):
    folder, bars = market
    code, deals = simulate(build(tmp_path, timeframe, InpMaxDrawdown="99", InpDailyProfit="0"), folder, timeframe=timeframe)
    py, _, _ = run_trend(bars, TrendConfig(long_swap=0, short_swap=0), costs=CostConfig(0, 0),
                         trade_from="2025-01-01", timeframe=timeframe)
    entries, exits = deals[deals.exit == 0].reset_index(), deals[deals.exit == 1].reset_index()
    assert code == 0 and len(py) > 15 and len(exits) == len(py)
    assert exits.side.tolist() == py.side.tolist()
    assert (entries.price[:len(py)] - py.entry).abs().max() < 0.02
    assert (exits.price - py.exit).abs().max() < 0.02


@pytest.mark.parametrize("timeframe, cap", [("1D", 0.002), ("4h", 0.004)])
def test_daily_profit_cap_matches_python(market, tmp_path, timeframe, cap):
    folder, bars = market
    # A big balance, because rounding to 0.01 lot moves the target price a little
    _, deals = simulate(build(tmp_path, timeframe, InpMaxDrawdown="99", InpDailyProfit=str(cap * 100)), folder,
                        balance=1e8, timeframe=timeframe)
    py, _, rm = run_trend(bars, TrendConfig(long_swap=0, short_swap=0), RiskConfig(daily_profit_cap=cap), CostConfig(0, 0),
                          trade_from="2025-01-01", timeframe=timeframe)
    exits = deals[deals.exit == 1].reset_index()
    assert rm.capped_days > 3 and len(exits) == len(py)
    assert (exits.price - py.exit).abs().max() < 0.05


def test_4h_bot_is_made_from_the_1d_bot():
    make = runpy.run_path(str(ROOT / "mt5/make_4h.py"))["make"]
    assert make() == (ROOT / "mt5/GoldTrendDemo4h.mq5").read_text()   # else run: python mt5/make_4h.py


def test_daily_loss_limit_stops_the_day(market, tmp_path):
    folder, _ = market
    _, free = simulate(build(tmp_path, "4h", InpDailyLoss="50", InpMaxDrawdown="99"), folder, timeframe="4h")
    _, tight = simulate(build(tmp_path, "4h", InpDailyLoss="0.1", InpMaxDrawdown="99"), folder, timeframe="4h")
    day = tight.time // 86400
    lost = (tight.pnl < -0.002 * 1e6).groupby(day).cumsum().shift(fill_value=0)
    assert not ((tight.exit == 0) & (lost > 0) & (day == day.shift())).any()
    assert len(tight) < len(free)


@pytest.mark.parametrize("timeframe", BOTS)
def test_refuses_real_account_and_starts_with_auto_off(market, tmp_path, timeframe):
    exe = build(tmp_path, timeframe)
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


def test_close_reasons(market, tmp_path):
    folder, bars = market
    exe = build(tmp_path, "4h", InpMaxDrawdown="99", InpDailyProfit="0.4")
    first = int(pd.Timestamp("2025-01-01").timestamp())
    r = subprocess.run([exe, folder / "bars.csv", folder / "4h.csv", "0", "1", "1", "1e8", str(first)],
                       capture_output=True, text=True, env={"WHY": "1"})
    why = pd.Series(re.findall(r"^WHY .*Why: (.*)$", r.stderr, flags=re.M))
    deals = pd.read_csv(io.StringIO(r.stdout), header=None, names=["time", "exit", "side", "price", "lots", "pnl"])
    exits = deals[deals.exit == 1].reset_index()
    _, _, rm = run_trend(bars, TrendConfig(long_swap=0, short_swap=0), RiskConfig(daily_profit_cap=0.004), CostConfig(0, 0),
                         trade_from="2025-01-01", timeframe="4h")
    assert len(why) == len(exits)
    capped = why == "day profit limit reached"
    assert abs(capped.sum() - rm.capped_days) <= 1 and (exits.pnl[capped] > 0).all()
    first_stop, moved = why == "stop loss hit", why == "moved stop hit, trend pulled back"
    assert first_stop.sum() > 0 and moved.sum() > 5
    by_bot = why.str.startswith("closed by the bot")      # price jumped past the new stop before it could be moved
    assert by_bot.sum() <= 2 and (first_stop | moved | capped | by_bot).all()
    assert (exits.pnl[first_stop] < 0).all() and exits.pnl[moved].mean() > exits.pnl[first_stop].mean()
