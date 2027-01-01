"""Consistency rule: the day ends at a share of the profit target, counted over every trade on the account."""
import numpy as np
import pandas as pd
import pytest

from test_mt5 import SCALP, build, pytestmark  # noqa: F401
from test_mt5_scalp import FIRST, minutes_file, run  # noqa: F401

BASE = {"InpDailyProfit": "0", "InpDailyLimit": "0", "InpTotalLimit": "0", "InpMaxCost": "0", "InpOneTrade": "false"}
RULE = {"InpProfitTarget": "2", "InpConsistency": "25"}                              # 0.5% of 10 million a day
CAP = 5e4


def days(x):
    return x.pnl.groupby((x.time - 3600) // 86400).sum()


@pytest.mark.parametrize("bot", (1, 2))
def test_day_ends_at_the_limit(minutes_file, tmp_path, bot):
    def go(path=minutes_file, **inputs):
        folder = tmp_path / str(len(list(tmp_path.iterdir())))
        folder.mkdir()
        return run(build(folder, SCALP[bot], **{**BASE, **inputs}), path, **({"M15": "1"} if bot == 2 else {}))[1]
    free, kept = days(go()), days(go(**RULE))
    assert (free > CAP * 1.05).sum() > 5 and (kept > CAP * 1.05).mean() < 0.01      # only a price gap can go past it
    assert (abs(kept - CAP) < CAP * 0.05).sum() > 5
    lower = days(go(**{**RULE, "InpConsistency": "90", "InpDailyProfit": "0.5"}))    # the lower of the two limits counts
    start = 1e7 + lower.cumsum() - lower
    assert (lower > 0.0055 * start).mean() < 0.1 and (lower > CAP * 3.6 * 1.05).sum() == 0      # counted from equity, so a trade held overnight shifts it


def test_open_trades_count_together_and_orders_wait(minutes_file, tmp_path):
    """Another bot's small trades next to a small account, so the limit is met by all trades together."""
    other = tmp_path / "other"
    t = np.arange(FIRST // 86400 * 86400 + 9 * 3600, FIRST + 86400 * 365, 86400)
    other.write_text("".join(f"{a},1\n{a + 36000},-1\n" for a in t))
    exe = build(tmp_path, SCALP[2], **BASE, **RULE)
    log = run(exe, minutes_file, 1, 0, 1e4, M15="1", OTHER=str(other), WHY="1", SHOW="1")[2]
    assert "Why: day's profit limit reached with all open trades" in log
    assert "no BUY order now: the day's profit limit is reached" in log or "no SELL order now: the day's profit limit is reached" in log
    assert "Consistency 25% of a 200.00 target: at most 50.00 a day" in log and "The total must reach" in log


def test_settings(minutes_file, tmp_path):
    exe = build(tmp_path, SCALP[1], InpProfitTarget="0", InpConsistency="40")
    assert run(exe, minutes_file)[0] == 2                                            # the rule needs a target
    off = build(tmp_path, SCALP[1])
    assert "Consistency rule OFF" in run(off, minutes_file, 1, 0, SHOW="1")[2]
