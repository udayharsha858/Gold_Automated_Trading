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
