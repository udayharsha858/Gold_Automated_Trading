"""Settings for a firm that forbids hedging and quick re-entries, the clock worked out from UTC, and the account number."""
import sys

import numpy as np
import pandas as pd
import pytest

from goldbot import one_trade
from goldbot.levels_filter import lines
from goldbot.luxlayout import features
from test_confluence import BARS, M
from test_mt5 import ROOT, SCALP, build, pytestmark  # noqa: F401
from test_mt5_one_trade import A, NAMES, OPEN, minutes, same
from test_mt5_scalp import FIRST, minutes_file, run  # noqa: F401

FULL = {**OPEN, "InpAgainst": "AGAINST_FULL"}


def entries(deals):
    return deals[(deals.exit == 0) & (deals.note != "another bot")]


@pytest.mark.parametrize("how", (1, 2))
def test_sl1_never_fills_beside_another_trade(minutes_file, tmp_path, how):
    """how 1: the bot sees the trade and takes its order away. 2: the other bot took it away before its trade, and it comes back."""
    opened, closed = minutes(A, 0)
    path = tmp_path / "other"
    path.write_text("".join(f"{t},{w}\n" for t, w in sorted([*((t, how) for t in opened if t >= FIRST), *((t, -1) for t in closed if t >= FIRST)])))
    exe = build(tmp_path, SCALP[2], **FULL, InpNoHedge="true")
    deals = run(exe, minutes_file, names=NAMES, NOTES="1", M15="1", OTHER=str(path))[1]
    taken = entries(deals).time.to_numpy()
    k = np.searchsorted(opened, taken, side="right") - 1
    inside = taken < closed[k]
    assert inside.sum() == 0 if how == 2 else inside.sum() <= 1                      # 1: only inside the very minute of the other entry, before the bot can look
    removed = one_trade.together(M, features(BARS, 300), lines(features(BARS, 900), level=25), remove=True)[1]
    assert same(removed, deals, "sl1:")[0] > 0.93 and len(taken) > 20


@pytest.mark.parametrize("kind,trades", ((3, True), (4, False)))
def test_trend_bot_clears_the_way(minutes_file, tmp_path, kind, trades):
    path = tmp_path / "other"
    path.write_text("".join(f"{t},{kind}\n" for t in M["t"] if t >= FIRST))          # an order waits at every moment
    plain = entries(run(build(tmp_path, SCALP[1], **OPEN), minutes_file, names=NAMES, NOTES="1")[1])
    (tmp_path / "x").mkdir()
    x = run(build(tmp_path / "x", SCALP[1], **OPEN, InpNoHedge="true"), minutes_file, names=NAMES, NOTES="1", OTHER=str(path))[1]
    assert list(entries(x).time) == list(plain.time) if trades else x is None        # a stranger's order is never touched, so no trade


def test_pause_after_a_close(minutes_file, tmp_path):
    for bot, env in ((1, {}), (2, {"M15": "1"})):
        gaps = []
        for n, wait in enumerate(("0", "60")):
            folder = tmp_path / f"{bot}{n}"
            folder.mkdir()
            opened, closed = minutes(A, 0)
            (folder / "other").write_text("".join(f"{t},{w}\n" for t, w in sorted([*((t, 1) for t in opened if t >= FIRST), *((t, -1) for t in closed if t >= FIRST)])))
            more = {**FULL, "InpUseDi": "false"} if bot == 2 else OPEN
            _, deals, log = run(build(folder, SCALP[bot], **more, InpReopenSeconds=wait), minutes_file, 1, 0, names=NAMES, NOTES="1", SHOW="1", OTHER=str(folder / "other"), **env)
            gaps.append("closed less than 60 seconds ago" in log)
            assert len(entries(deals)) > 10
        assert gaps == [False, True]


@pytest.mark.parametrize("ahead", (0, 3))
def test_clock_from_utc(minutes_file, tmp_path, ahead):
    """Another broker clock, without summer time: the same trades, and the day starts at 22:00 UTC."""
    bars = pd.read_csv(minutes_file, header=None)
    shift = M["utc"] - M["t"] + ahead * 3600
    bars[0] = bars[0] + shift
    bars.to_csv(tmp_path / "moved.csv", header=False, index=False)
    a = entries(run(build(tmp_path, SCALP[1], **OPEN), minutes_file, names=NAMES, NOTES="1")[1])
    (tmp_path / "x").mkdir()
    exe = build(tmp_path / "x", SCALP[1], **OPEN, InpClock="CLOCK_UTC", InpResetHour="22")
    _, b, log = run(exe, tmp_path / "moved.csv", 1, 0, names=NAMES, NOTES="1", AHEAD=str(ahead), SHOW="1")
    back = dict(zip(bars[0], M["t"]))
    first = set(a.time), {back[t] for t in entries(b).time}
    assert len(a) > 20 and len(first[0] & first[1]) >= 0.97 * max(map(len, first))
    assert f"UTC +{ahead}.0 hours. The firm's day starts at {(22 + ahead) % 24:02d}:00 broker time" in log


@pytest.mark.parametrize("bot", (1, 2))
def test_account_number(minutes_file, tmp_path, bot):
    """The simulated account has number 1."""
    env = {"names": NAMES, "NOTES": "1", **({"M15": "1"} if bot == 2 else {})}
    plain = build(tmp_path, SCALP[bot], **OPEN)
    assert run(plain, minutes_file, 0, 0, **env)[0] == 1                             # no demo account
    assert run(plain, minutes_file, COMPANY="FundYourFX", **env)[1] is None          # signals only
    for n, (number, code) in enumerate((("1", 0), ("2", 1))):
        (tmp_path / str(n)).mkdir()
        exe = build(tmp_path / str(n), SCALP[bot], **OPEN, InpAccount=number)
        got = run(exe, minutes_file, 0, 0, COMPANY="FundYourFX", **env)
        assert got[0] == code and (got[1] is not None) == (code == 0)


@pytest.mark.parametrize("bot", (1, 2))
def test_the_settings_file_for_the_account(minutes_file, tmp_path, bot):
    """Both bots start and trade with every value of the file, and an open trade is closed before news."""
    sys.path.insert(0, str(ROOT / "mt5"))
    from make_set import FIRM, ONLY, settings
    source = (ROOT / f"mt5/{SCALP[bot]}.mq5").read_text()
    change = {**FIRM, **ONLY.get(SCALP[bot], {})}
    values = settings(source, change)
    assert all(v.replace(".", "").replace("-", "").isdigit() or v in ("true", "false", "USD") for v in values.values())
    news = tmp_path / "news"
    news.write_text("".join(f"{t},3,x\n" for t in range(FIRST // 86400 * 86400 + 61200, FIRST + 86400 * 400, 86400)))
    exe = build(tmp_path, SCALP[bot], **{**change, "InpAccount": "1", "InpStartBalance": "1e7"})
    env = {"M15": "1"} if bot == 2 else {}
    code, deals, log = run(exe, minutes_file, 0, 0, names=NAMES, NOTES="1", COMPANY="FundYourFX", NEWS=str(news), AHEAD="3", WHY="1", **env)
    ins = deals[deals.exit == 0]
    at = ins.time % 86400
    assert code == 0 and len(ins) > 5 and "before the news" in log
    assert not ((at >= 61200 - 420) & (at < 61200 + 360)).any()
