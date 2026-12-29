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

# One week demo test: GoldScalpDipDemo.mq5 (5m) and GoldScalpSl1Demo.mq5 (15m)

Two rules are on, each with its own bot id, one trade at a time and 0.25% risk. **Demo only, none is proven.** Expected from our test at BrightFunded costs, with the 8% cost limit:

| Rule | Bot, chart | Trades a week in 2026: usual (range) | Won 2024-2026 | Profit factor 2024-2026 | 2009-2026 |
|---|---|---|---|---|---|
| Trend | Dip, 5m | 6 (3 to 10) | 55% | 1.09 | 1.09 |
| SL1 touch, ADX and DI filter | Sl1, 15m | 2 (1 to 4) | 30% | 1.10 | 1.04 |
| Both together | | 8 (5 to 13) | 44% | 1.10 | 1.06 |

In 2026, eight of ten weeks ended between -0.5% and +1.8%, and half of the weeks made money, so one week shows whether the bots work, not whether the rules earn. The cost limit
was chosen after seeing which years lost, so these numbers are flattering (`docs/spread_stop_test_results.md`).

**Cost limit, since 29 Dec 2026:** a signal is skipped when the broker's spread at that moment plus `InpExtraCost` ($0.28 for commission and slippage) is over 8% of the stop
distance. With a $0.20 spread the stop must be at least $6.00 away. The chart shows the present share, and the Experts tab lists each skipped signal. `InpMaxCost` = 0 switches it off.

## Set up on a Mac

1. Install MetaTrader 5 from metatrader5.com and log in to a **demo** account of the hedging type. Bots do not run on accounts whose company or server name has "bright".
2. File > Open Data Folder, then MQL5 > Experts. Copy both `.mq5` files there.
3. Open MetaEditor (F4), open each file and press Compile (F7). It must say 0 errors.
4. Open two gold charts, one 5m and one 15m. Drag `GoldScalpDipDemo` to the 5m chart and `GoldScalpSl1Demo` to the 15m chart, and allow algo trading in the window that opens.
5. Turn on Algo Trading at the top, then press the AUTO button on each chart. It starts OFF every time MT5 starts.
6. The Mac must stay awake with MT5 open. Open trades keep their stop loss at the broker, but nothing else happens while MT5 is closed.

The Other rule is off since 29 Dec 2026, Uday's choice: it lost in each of the years 2022 to 2026 (profit factor 0.84). `InpAllSignals` = true in the Dip bot's settings (F7 on the
chart) switches it on, for about 15 more trades a week.

## Results

- The text on each chart shows won trades and total for each rule, and why the last trade closed.
- File > Open Data Folder > MQL5 > Files has `GoldScalpDipDemo_trades.csv` and `GoldScalpSl1Demo_trades.csv`: one line for each closed trade with its rule, prices, result, note at entry
  and close reason. They open in Numbers or Excel.
- MT5's own report: Toolbox > History, right click, Report.

## The rules

- **Dip bot:** a 5m candle closes 1.17 ATR from its 7-candle average. With the 30m and 1h trend it is a Trend trade, otherwise an Other trade, taken only if that rule is on. 03:00-12:00 New York, five trades a day
  for each rule. No fixed target: in profit it closes when movement is weak. Stop 2.5 x ATR(200), moved to the entry plus costs once the profit is as big as the stop. Closed at 16:30
  New York. The note keeps the signs seen: `sweep`, `choch`, `line` or `none`. The clock line on the chart must show the right New York time, otherwise change `InpServerAhead`.
- **Sl1 bot:** the same signal on 15m, any time of day. D = 2.5 x ATR(200), fixed when the signal candle closes. A limit order waits at SL1 (1 D), the stop is at 2.1 D, just beyond SL2,
  and profit is taken at TP2. The order is cancelled if TP1 comes first.
  While ADX(14) is 25 or more (Uday chose 25 over 22, `docs/sl1_filter_analysis.md`) and the DI lines point against the trade in the last finished candle, no order waits; if price touches SL1 then, the signal is dropped. Set `InpUseDi` to
  false for the plain rule (about 5 trades a week, `docs/sl1_filter_test_results.md`). With AUTO off, the bot shows each signal once and does not follow it. Order and trade end after five trading days, so a trade can stay open overnight and over a weekend. The note says
  whether the 30m and 1h trend was with or against it.
- No rule takes profit before 60 seconds; a stop loss at the broker can close a trade sooner.
- A new trade is refused if the day could then lose 3% or the account 6%. Closed trades and the open risk of every trade on the account count, whichever bot opened them. The day also ends at +3%.

Tested in the simulated MT5 (`tests/test_mt5_dip.py`, `tests/test_mt5_sl1.py`). On real prices without costs from four half-years, the Trend rule matched all 756 Python trades, and the SL1
rule 265 of 276; with the cost limit 165 of 165 and 148 of 152; the Other rule was checked on made-up prices only. Not compiled in MetaEditor yet.
