"""When the stop loss goes to the broker: at the start, a wide one first, or none until the minimum duration."""
import io

import pandas as pd
import pytest

from test_mt5 import SCALP, build, pytestmark  # noqa: F401
from test_mt5_limits import limits
from test_mt5_scalp import FIRST, minutes_file, run  # noqa: F401

BASE = {"InpDailyProfit": "0", "InpDailyLimit": "0", "InpTotalLimit": "0", "InpMaxCost": "0"}


@pytest.mark.parametrize("bot", (1, 2))
def test_no_trade_closes_before_the_minimum(minutes_file, tmp_path, bot):
    def go(**inputs):
        folder = tmp_path / str(len(list(tmp_path.iterdir())))
        folder.mkdir()
        env = {"RECORD": str(folder / "record.csv"), "SHOW": "1", "NEWS": str(news), **({"M15": "1"} if bot == 2 else {})}
        code, deals, log = run(build(folder, SCALP[bot], **BASE, **inputs), minutes_file, 1, 0, **env)
        return pd.read_csv(env["RECORD"]), deals, log
    news = tmp_path / "news"                                                         # always news: the real stop is still placed
    news.write_text("".join(f"{t},3,x\n" for t in range(FIRST // 600 * 600, FIRST + 86400 * 400, 600)))
    hold = "1800" if bot == 1 else "7200"
    more = {"InpNewsNew": "NEW_ALLOW", "InpHoldSeconds": hold, **({"InpUseDi": "false", "InpAgainst": "AGAINST_FULL"} if bot == 2 else {})}
    start, deals, _ = go(**more)
    early = "Closed before the minimum"
    assert (start[early] == "YES").sum() > 5
    for choice in ("STOP_NONE", "STOP_WIDE"):
        x, other, log = go(**more, InpFirstStop=choice)
        fast = x[x[early] == "YES"]
        assert len(fast) == 0 if choice == "STOP_NONE" else len(fast) < (start[early] == "YES").sum() / 2
        assert (x["Why it closed"] == "past its stop when the minimum duration ended").any()
        assert x["Why it closed"].str.contains("stop loss hit").any()                # the real stop is at the broker afterwards
        assert other.lots.iloc[0] == deals.lots.iloc[0]                              # the size comes from the real stop
        assert "The real stop comes after " + hold + " seconds" in log and ("stop NONE yet" in log) == (choice == "STOP_NONE")


def test_wide_stop_distance_and_setting(minutes_file, tmp_path):
    exe = build(tmp_path, SCALP[2], InpWideStop="1")
    assert run(exe, minutes_file, M15="1")[0] == 2


@pytest.mark.parametrize("bot", (1, 2))
def test_the_firms_limit_still_holds(minutes_file, tmp_path, bot):
    """Without a stop a young trade may pass the bot's own loss level, but it closes before the firm's."""
    more = {"InpUseDi": "false", "InpAgainst": "AGAINST_FULL"} if bot == 2 else {}
    exe = build(tmp_path, SCALP[bot], **{**BASE, **more, "InpTotalLimit": "1.5", "InpSafety": "50"}, InpTotalType="TOTAL_TRAIL_EQUITY", InpFirstStop="STOP_NONE", InpHoldSeconds="28800")
    x = limits(exe, minutes_file, **({"M15": "1"} if bot == 2 else {}))
    assert ((x.open > 0) & (x.equity <= x.total_bot)).any()                          # it waited
    assert ((x.open > 0) & (x.equity <= (x.total + x.total_bot) / 2)).sum() == 0     # and closed at the first look past half the margin
