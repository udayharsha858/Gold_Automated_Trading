"""Nothing is placed or changed around high impact US news: both bots with a made-up news calendar, against goldbot/one_trade.py."""
import numpy as np
import pandas as pd
import pytest

from goldbot import one_trade
from goldbot.levels_filter import lines
from goldbot.luxlayout import features
from goldbot.news_pause import pauses
from test_confluence import BARS, M
from test_mt5 import SCALP, build, pytestmark  # noqa: F401
from test_mt5_one_trade import NAMES, OPEN
from test_mt5_scalp import FIRST, minutes_file, run  # noqa: F401

OFFSET = 900
T = M["t"]
# Far more news than in real life, so that enough trades fall into a pause
RELEASES = np.sort(np.concatenate([d + np.arange(8 * 3600 + OFFSET, 21 * 3600, 5400) for d in np.unique(T // 86400 * 86400)]))
PAUSE = pauses(T, RELEASES)
INPUTS = {**OPEN, "InpOneTrade": "false"}


def calendar(path, importance=3, code="nonfarm-payrolls", currency="USD"):
    path.write_text("".join(f"{t},{importance},{code},{currency}\n" for t in RELEASES))
    return str(path)


def entries(x):
    return x[x.exit == 0]


def paused(times):
    return PAUSE[np.searchsorted(T, times)]


@pytest.mark.parametrize("bot", (1, 2))
def test_same_trades_as_python(minutes_file, tmp_path, bot):
    (tmp_path / "gone").mkdir()
    exe = build(tmp_path, SCALP[bot], **INPUTS, **({"InpAgainst": "AGAINST_FULL"} if bot == 2 else {}))
    more = {"names": NAMES, "NOTES": "1", **({"M15": "1"} if bot == 2 else {})}
    news = calendar(tmp_path / "news")
    on, off = (entries(run(exe, minutes_file, 1, 0, **more, **env)[1]) for env in ({"NEWS": news}, {}))
    assert paused(off.time).sum() >= 5
    if bot == 1:
        assert not paused(on.time).any()
    else:
        gone = entries(run(build(tmp_path / "gone", SCALP[2], **INPUTS, InpAgainst="AGAINST_FULL", InpNewsOrder="ORDER_REMOVE"), minutes_file, 1, 0, **more, NEWS=news)[1])
        assert paused(on.time).any() and not paused(gone.time).any()                 # an order that waits stays, unless the setting takes it away
    py = one_trade.together(M, features(BARS, 300), lines(features(BARS, 900), level=25), rule=False, pause=PAUSE)[bot - 1]
    at = T[np.searchsorted(M["utc"], py.entry_time)]
    py, seen = set(at[at >= FIRST]), set(on.time)
    # SL1: when TP1 or SL1 ends a signal inside a pause, the bot sees it only after the pause and misses a signal of the candle in between
    assert len(py & seen) >= (0.95 if bot == 1 else 0.9) * max(len(py), len(seen)) and len(py) > 20
    quiet = entries(run(exe, minutes_file, 1, 0, **more, NEWS=calendar(tmp_path / "low", 2, "factory-orders"))[1])
    assert list(quiet.time) == list(off.time)                                        # medium impact news does not count
    chair = entries(run(exe, minutes_file, 1, 0, **more, NEWS=calendar(tmp_path / "chair", 2, "fed-chair-speech"))[1])
    assert list(chair.time) == list(on.time)
    assert paused(entries(run(exe, minutes_file, **more, NEWS=news)[1]).time).any()  # the strategy tester has no calendar


def test_nothing_changes_in_a_pause(minutes_file, tmp_path):
    for bot in (1, 2):
        (tmp_path / str(bot)).mkdir()
        exe = build(tmp_path / str(bot), SCALP[bot], **INPUTS)
        log = run(exe, minutes_file, 1, 0, LOG="1", NEWS=calendar(tmp_path / "news"), **({"M15": "1"} if bot == 2 else {}))[2]
        sent = np.array([int(line.split()[1]) for line in log.splitlines() if line.startswith("SENT ")])
        assert len(sent) > 50 and not paused(sent).any()


@pytest.mark.parametrize("bot", (1, 2))
def test_chart_text(minutes_file, tmp_path, bot):
    exe = build(tmp_path, SCALP[bot], **INPUTS)
    more = {"SHOW": "1", **({"M15": "1"} if bot == 2 else {})}
    good = run(exe, minutes_file, 1, 0, NEWS=calendar(tmp_path / "news"), **more)[2]
    assert "Next news: nonfarm-payrolls at " in good and "NEWS PAUSE now: nonfarm-payrolls" in good and "CANNOT" not in good
    bad = run(exe, minutes_file, 1, 0, **more)[2]
    assert "NEWS CALENDAR CANNOT BE READ (check InpNewsCurrencies). Trades are NOT paused for news" in bad and bad.count("news calendar cannot be read") == 1


def test_every_option(minutes_file, tmp_path):
    """On the Trend bot, and the ones for a waiting order on the SL1 bot."""
    short = tmp_path / "short"                                                       # three months are enough here
    short.write_text("".join(line for line in minutes_file.open() if int(line.split(",")[0]) < FIRST + 90 * 86400))

    def opened(bot, news, **inputs):
        folder = tmp_path / f"{len(list(tmp_path.iterdir()))}"
        folder.mkdir()
        code, x, log = run(build(folder, SCALP[bot], **INPUTS, **inputs), short, 1, 0, names=NAMES, NOTES="1", SHOW="1", WHY="1", **({"NEWS": news} if news else {}), **({"M15": "1"} if bot == 2 else {}))
        return (np.array([]) if x is None else entries(x).time.to_numpy()), log
    red, medium, low, euro = calendar(tmp_path / "a"), calendar(tmp_path / "b", 2, "x"), calendar(tmp_path / "c", 1, "x"), calendar(tmp_path / "d", 3, "x", "EUR")
    on, free = opened(1, red)[0], opened(1, red, InpNewsPause="false")[0]
    assert len(on) < len(free) and paused(free).any()
    assert list(opened(1, medium, InpNewsLevel="NEWS_MEDIUM")[0]) == list(on) and list(opened(1, low, InpNewsLevel="NEWS_ALL")[0]) == list(on)
    assert paused(opened(1, low, InpNewsLevel="NEWS_MEDIUM")[0]).any()
    assert list(opened(1, euro, InpNewsCurrencies='" usd, EUR"')[0]) == list(on) and list(opened(1, euro, InpNewsCurrencies='"ALL"')[0]) == list(on)
    assert "CANNOT BE READ" in opened(1, red, InpNewsCurrencies='"US"')[1]
    assert paused(opened(1, red, InpNewsNew="NEW_ALLOW")[0]).any()
    assert not len(opened(1, None, InpNewsUnknown="UNKNOWN_BLOCK")[0]) and not len(opened(2, None, InpNewsUnknown="UNKNOWN_BLOCK")[0])
    closed, managed = opened(1, red, InpNewsOpen="OPEN_CLOSE")[1], opened(1, red, InpNewsOpen="OPEN_MANAGE")[1]
    assert "Why: closed before the news" in closed and "closed before the news" not in managed and "stays as it is" not in managed
    assert "Why: closed before the news" in opened(2, red, InpNewsOpen="OPEN_CLOSE")[1]
    assert paused(opened(2, red, InpNewsNew="NEW_ALLOW")[0]).any() and not paused(opened(2, red, InpNewsNew="NEW_ALLOW", InpNewsOrder="ORDER_REMOVE")[0]).any()
