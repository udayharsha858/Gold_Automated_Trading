from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

from goldbot.backtest import run, simulate_day, summary
from goldbot.config import CostConfig, RiskConfig, StrategyConfig
from goldbot.data import decode
from goldbot.risk import RiskManager
from goldbot.strategy import Order, daily_trend, plan_day

CFG = StrategyConfig()
BUY = Order(1, 2000.0, 1990.0, 2025.0)
SELL = Order(-1, 1980.0, 1990.0, 1955.0)


def day(rows, start=7 * 60):
    df = pd.DataFrame(rows, columns=["open", "high", "low", "close"], dtype=float)
    df["minute"] = [start + 5 * i for i in range(len(df))]
    df.index = pd.Timestamp("2024-01-10", tz="UTC") + pd.to_timedelta(df.minute, unit="min")
    return df


def test_plan_places_stop_orders_outside_range():
    buy, sell = plan_day(2010, 2000, 0, replace(CFG, use_trend_filter=False))
    assert buy.entry > 2010 and buy.stop == pytest.approx(2000)
    assert sell.entry < 2000 and sell.stop == pytest.approx(2010)
    assert buy.target - buy.entry == pytest.approx(CFG.target_r * buy.risk)


def test_plan_filters_and_caps():
    assert plan_day(2002, 2000, 1, CFG) == []            # too quiet
    assert plan_day(2040, 2000, 1, CFG) == []            # already moved
    assert plan_day(2010, 2000, 0, CFG) == []            # no clear trend
    assert [o.side for o in plan_day(2010, 2000, -1, CFG)] == [-1]
    order, = plan_day(2028, 2000, 1, CFG)
    assert order.risk == pytest.approx(order.entry * 0.006)


def test_trend():
    up = pd.Series(np.linspace(1800, 2000, 80))
    assert daily_trend(up, CFG) == 1
    assert daily_trend(up[::-1].reset_index(drop=True), CFG) == -1
    assert daily_trend(up[:30], CFG) == 0


def test_target_and_session_end():
    r = simulate_day(day([(1995, 2001, 1994, 2001), (2001, 2030, 2000.5, 2029)]), [BUY], CFG)
    assert r[4:] == (2025.0, "target")
    r = simulate_day(day([(1995, 2001, 1994, 2001), (2001, 2005, 1999, 2004)]), [BUY], CFG)
    assert r[4:] == (2004.0, "session end")


def test_stop_wins_when_bar_touches_both():
    r = simulate_day(day([(1995, 2001, 1994, 2001), (2001, 2030, 1985, 2010)]), [BUY], CFG)
    assert r[4:] == (1990.0, "stop")


def test_gaps_fill_at_open():
    r = simulate_day(day([(2003, 2004, 2002, 2003), (1985, 1986, 1980, 1981)]), [BUY], CFG)
    assert r[2] == 2003.0 and r[4] == 1985.0


def test_breakeven_starts_next_bar():
    bars = day([(1995, 2001, 1994, 2001), (2001, 2016, 1999, 2015), (2015, 2015, 1998, 1999)])
    assert simulate_day(bars, [BUY], CFG)[4:] == (2000.0, "breakeven")


def test_short_mirrors_long():
    r = simulate_day(day([(1985, 1986, 1979, 1979), (1979, 1979.5, 1950, 1951)]), [BUY, SELL], CFG)
    assert r[0].side == -1 and r[4:] == (1955.0, "target")


def test_no_entry_after_cutoff():
    assert simulate_day(day([(1995, 2001, 1994, 2001)], start=16 * 60), [BUY], CFG) is None


def test_risk_size_includes_costs():
    rm = RiskManager(RiskConfig())
    assert rm.size(2000, 1990, 0.5) * 10.5 == pytest.approx(50)
    assert rm.size(2000, 1999.99) * 2000 == pytest.approx(100_000)   # leverage cap


def test_daily_limit_and_halt():
    rm = RiskManager(RiskConfig())
    rm.record(-201)
    assert not rm.can_trade() and rm.size(2000, 1990) == 0
    rm.new_day()
    assert rm.can_trade()
    rm.record(-900)
    rm.new_day()
    assert rm.halted and not rm.can_trade()


def random_walk(days=200, seed=1):
    idx = pd.date_range("2024-01-01", periods=days * 288, freq="5min", tz="UTC")
    idx = idx[idx.weekday < 5]
    path = 2000 * np.exp(np.cumsum(np.random.default_rng(seed).normal(0, 0.0005, len(idx) * 5)))
    m = path.reshape(-1, 5)
    return pd.DataFrame({"open": m[:, 0], "high": m.max(1), "low": m.min(1), "close": m[:, -1]}, index=idx)


def test_future_bars_do_not_change_past_trades():
    bars = random_walk()
    cut = pd.Timestamp("2024-06-03", tz="UTC")
    a, _ = run(bars, halt=False)
    b, _ = run(bars[bars.index < cut], halt=False)
    assert len(b) > 5
    pd.testing.assert_frame_equal(a.iloc[:len(b)], b)


def test_random_prices_show_no_edge():
    """A backtester that finds profit in noise is broken."""
    rs = pd.concat([run(random_walk(400, s), costs=CostConfig(0, 0), halt=False)[0].r for s in range(6)])
    assert len(rs) > 300
    assert rs.mean() / (rs.std() / len(rs) ** 0.5) < 2.5


def test_costs_reduce_result():
    bars = random_walk()
    free = summary(run(bars, costs=CostConfig(0, 0), halt=False)[0], 10_000)
    paid = summary(run(bars, halt=False)[0], 10_000)
    assert paid["avg_r"] < free["avg_r"]


def test_decode_reads_london_minus_five_in_summer_and_winter():
    df = decode(b"20240710 083000;2000;2002;1999;2001;0\n20240110 083000;2000;2002;1999;2001;0\n")
    assert df.index[0] == pd.Timestamp("2024-07-10 12:30", tz="UTC")
    assert df.index[1] == pd.Timestamp("2024-01-10 13:30", tz="UTC")
    assert df.iloc[0].tolist() == [2000, 2002, 1999, 2001]
