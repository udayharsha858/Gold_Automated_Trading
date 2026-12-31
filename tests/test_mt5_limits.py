"""Prop firm limits and the minimum trade duration of the two demo bots, in the simulated MT5."""
import io
import os
import subprocess

import numpy as np
import pandas as pd
import pytest

from test_mt5 import ROOT, SCALP, build, pytestmark  # noqa: F401
from test_mt5_scalp import FIRST, minutes_file, run  # noqa: F401

START = 1e7
BASE = {"InpUseDi": "false", "InpSkipAgainst": "false", "InpMaxCost": "0", "InpDailyProfit": "0"}
COLUMNS = ["t", "balance", "equity", "daily", "daily_bot", "total", "total_bot", "open"]


def limits(exe, path, **env):
    """What the bot saw and its limits, once a minute, and the trades."""
    out = subprocess.run([exe, path, "none", "0.2", "1", "1", str(START), str(FIRST)], capture_output=True, text=True, check=True,
                         env={**os.environ, "LIMITS": "1", **env}).stdout
    rows = [line[2:] for line in out.splitlines() if line.startswith("L,")]
    return pd.read_csv(io.StringIO("\n".join(rows)), header=None, names=COLUMNS)


def test_both_bots_share_the_same_limit_code():
    a, b = ((ROOT / f"mt5/{x}.mq5").read_text() for x in SCALP[1:])
    for first, last in (("enum ENUM_DAY_FROM", 'input group "TRADING RULES"'), ("//| Remember balance and equity", "double DayTarget()")):
        assert a[a.index(first):a.index(last)] == b[b.index(first):b.index(last)]


@pytest.mark.parametrize("day_from,of,kind,stops,hour", (
    ("DAY_HIGHER", "SIZE_START", "TOTAL_FIXED", "false", 1), ("DAY_BALANCE", "SIZE_DAY", "TOTAL_TRAIL_BALANCE", "false", 0),
    ("DAY_EQUITY", "SIZE_START", "TOTAL_TRAIL_EQUITY", "true", 22)))
def test_floors(minutes_file, tmp_path, day_from, of, kind, stops, hour):
    x = limits(build(tmp_path, SCALP[2], **BASE, InpDailyFrom=day_from, InpDailyOf=of, InpTotalType=kind, InpTrailStops=stops, InpResetHour=str(hour), InpResetMinute="30"), minutes_file, M15="1")
    day = (x.t - hour * 3600 - 1800) // 86400
    new = day != day.shift()
    before = x[["balance", "equity"]].shift().fillna(START)
    at_start = before.where(new).ffill()
    ref = {"DAY_HIGHER": at_start.max(axis=1), "DAY_BALANCE": at_start.balance, "DAY_EQUITY": at_start.equity}[day_from]
    size = 0.04 * (START if of == "SIZE_START" else ref)
    assert np.allclose(x.daily, ref - size, atol=0.02) and np.allclose(x.daily_bot, ref - 0.75 * size, atol=0.02)
    peak = {"TOTAL_FIXED": pd.Series(START, x.index), "TOTAL_TRAIL_BALANCE": at_start.balance.cummax(), "TOTAL_TRAIL_EQUITY": x.equity.cummax()}[kind]
    total = peak - 0.08 * START
    assert new.sum() > 20 and x.equity.nunique() > 100
    assert np.allclose(x.total, np.minimum(total, START) if stops == "true" else total, atol=0.02) and np.allclose(x.total_bot - x.total, 0.02 * START, atol=0.02)


@pytest.mark.parametrize("bot", SCALP[1:])
def test_trades_close_at_the_safety_margin(minutes_file, tmp_path, bot):
    """A limit that trails the equity rises while a trade is in profit, so an open trade can meet it before its stop."""
    more = {k: v for k, v in BASE.items() if k not in ("InpUseDi", "InpSkipAgainst") or bot == SCALP[2]}
    exe = build(tmp_path, bot, **more, InpRiskPercent="1", InpDailyLimit="0", InpTotalLimit="1.5", InpTotalType="TOTAL_TRAIL_EQUITY")
    x = limits(exe, minutes_file, **({"M15": "1"} if bot == SCALP[2] else {}))
    assert ((x.open > 0) & (x.equity <= x.total_bot)).sum() == 0                    # closed at the first look
    assert x.balance.nunique() >= 2 and (x.equity <= x.total_bot).any() and (x.equity > x.total).all()
    assert x.balance[x.equity <= x.total_bot].nunique() <= 1                         # and nothing is traded after that


@pytest.mark.parametrize("bot,seconds", ((SCALP[1], 1800), (SCALP[2], 7200)))
def test_minimum_duration(minutes_file, tmp_path, bot, seconds):
    env = {"RECORD": str(tmp_path / "record.csv"), **({"M15": "1"} if bot == SCALP[2] else {})}
    more = {k: v for k, v in BASE.items() if k not in ("InpUseDi", "InpSkipAgainst") or bot == SCALP[2]}
    deals = run(build(tmp_path, bot, **more, InpAutoAtStart="true", InpDailyLimit="0", InpTotalLimit="0", InpHoldSeconds=str(seconds)), minutes_file, 1, 0, **env)[1]
    x = pd.read_csv(env["RECORD"])
    early = x["Closed before the minimum"] == "YES"
    assert len(x) > 10 and early.any() and (~early).any() and (early == (x["Seconds held"] < seconds)).all()
    assert x["Why it closed"][early].str.contains("stop").all()
    a, b = deals[deals.exit == 0].time.to_numpy(), deals[deals.exit == 1].time.to_numpy()
    assert (x["Seconds held"].to_numpy() == (b - a[:len(b)])[:len(x)]).all()


def test_no_trades_on_prop_accounts(minutes_file, tmp_path):
    exe = build(tmp_path, SCALP[2], **BASE)
    for name in ("FTMO", "The5ers Ltd", "Funded Trader"):
        assert run(exe, minutes_file, COMPANY=name, M15="1")[:2] == (0, None)
