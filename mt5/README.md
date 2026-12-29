# MT5 demo bots

- `GoldTrendDemo.mq5`: daily bars, about 8 trades a year.
- `GoldTrendDemo4h.mq5`: 4-hour bars, about 48 trades a year, plus a 2% daily loss limit. Written by
  `make_4h.py` from the daily bot: change that one, then run `python mt5/make_4h.py`.

Run one at a time. Everything below applies to both.

`GoldTrendDemo.mq5` trades the trend strategy inside MetaTrader 5. It uses the same rules as `goldbot/trend.py`
and `tradingview/gold_trend.pine`; change all three together. It refuses to start on a real account.

It is an MT5 Expert Advisor because the official Python package only has Windows builds, while Expert Advisors
run in MT5 on Mac and Windows.

Tested in a simulated MT5 (`tests/test_mt5.py`). On 2009-2026 prices without costs, trades start on the same bar as
Python in 141 of 141 cases (1D) and 819 of 819 (4h). Neither has been compiled in MetaEditor yet.

- **AUTO button:** starts OFF. OFF shows the signal and removes waiting orders; an open trade is still managed.
- **Stop loss:** sent with every order, so it stays at the broker if MT5 closes. Trailing needs MT5 running.
- **Size:** at most 0.5% of the balance at risk. If 0.01 lot risks more than that, no order is placed.
- **Daily profit cap:** at +3% on the day the trade closes and nothing opens until tomorrow. `InpDailyProfit`, 0 turns it off.
  See `docs/daily_profit_cap.md`.
- **Why a trade closed:** the text on the chart shows the last closed trade, its result and the reason, and an alert says so.
- **Safety stop:** no new trades after a 10% fall from the peak balance. `InpResetSafety` restarts it. The 4h rules came close in the
  backtest, with a 9.7% fall by December 2019.
- **Passwords:** log in inside MT5 only. None belong in this repository.

# GoldScalpDemo.mq5 (5m and 15m scalping)

Same rules as `tradingview/gold_scalp_mtf.pine` and `strong_break` with the `wide` exit in `goldbot/confluence.py`; change all three
together. **Demo only, no edge proven:** at BrightFunded costs and 0.25% risk the backtest is -2.9% on 5m and -16.2% on 15m over
2009-2026 (`docs/confluence_test_results.md`).

- **Chart:** gold, 5m or 15m. The bot reads 30m, 1h and daily history by itself.
- **Trades:** at most one in 03:00-06:00 and one in 08:00-12:00 New York time. Closed at 16:30 New York.
- **Hold time:** the target is placed only after 60 seconds (`InpHoldSeconds`). The stop loss is at the broker from the start, so a
  stop-out can still happen sooner.
- **Prop accounts:** a real account is refused. If the broker or server name contains "bright", the bot shows signals and never trades.
- **AUTO button:** starts OFF. OFF still manages an open trade.
- **Limits:** risk 0.25% a trade, day closed at +3%, no new trade once it could take the day past -3% or the account past -6%.
- **Broker clock:** the chart text says what the time in New York should be. If it is wrong, change `InpServerAhead` (hours the
  broker's clock is ahead of New York, usually 7).

Tested in the simulated MT5 (`tests/test_mt5_scalp.py`). On real 2009-2026 prices without costs, 1,784 of Python's 1,803 trades on 5m and
1,756 of 1,762 on 15m open in the same minute, side and price; the rest are around gaps in the price data. Not compiled in MetaEditor yet.

# GoldScalpDipDemo.mq5 (5m, with the 30m and 1h trend)

The current scalping demo. Same rules as `tradingview/gold_scalp_dip.pine` and the `dip` entry with the `move` exit in `goldbot/luxlayout.py`; change all
three together. **Demo only, no edge proven:** profit factor 0.74 over 2009-2026 and 1.05 in 2024-2026 at BrightFunded costs on 5m
(`docs/luxalgo_layout_test_results.md`). 15m also runs but did worse (0.75 and 0.83).

- **Entry:** 30m and 1h agree, and a candle closes 1.17 ATR against them from its 7-candle average. 03:00-12:00 New York, about one or two trades a day.
- **Exit:** no fixed target. In profit it closes at a candle close where movement is weak. The stop is 2.5 x ATR(200) and moves to the entry plus costs
  once the profit is as big as the stop. Closed at 16:30 New York.
- **Hold time:** the bot closes nothing before 60 seconds; the stop loss at the broker still can.
- **Signs:** equal highs/lows sweep, CHoCH and trend line break in the last 24 candles are written in the order's comment (`dip: sweep choch line` or
  `dip: none`), so MT5's history keeps them. The chart text counts wins with and without signs. They do not change the trades.
- Demo lock, "bright" accounts signals only, AUTO starting OFF, loss limits and broker clock check are the same as for `GoldScalpDemo.mq5`.
- Run only one bot on an account.

Tested in the simulated MT5 (`tests/test_mt5_dip.py`). On real prices without costs, from four half-years between 2010 and 2026, all 756 Python trades open in
the same minute, side and price, with one extra; 96 to 100% close at about the same price. Not compiled in MetaEditor yet.
