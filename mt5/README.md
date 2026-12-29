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
