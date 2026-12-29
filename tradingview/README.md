# See the strategies in TradingView

- `gold_trend_auto.pine`: trend rules on the chart's own timeframe. Changing the timeframe changes the signals.
- `gold_trend.pine`: daily signals on every chart. The MT5 bot follows this one.
- `gold_breakout.pine`: the session breakout, for comparison.
- `gold_scalp.pine`: scalping for 5m and 15m. **Demo only:** the rule did not pass our tests (`docs/scalp_v2_test_results.md`).
- `gold_scalp_mtf.pine`: scalping for 5m and 15m with 30m and 1h trend and ADX confirmation, a 60-second hold rule, and our own versions of the features
  on Uday's chart. **Demo only:** it did not pass our tests (`docs/confluence_test_results.md`).
- `gold_scalp_sl1.pine`: Uday's SL1 pattern, for 15m. Draws SL1, SL2, TP1 and TP2 of the latest signal (on 5m too) and shows D. Buys or sells when price touches SL1, stop just beyond
  SL2, profit at TP2. Skips the trade when ADX and the DI lines are against it. **Demo only:** profit factor 1.04 over 2009-2026, 1.10 in 2024-2026 with the cost limit.
  In PineTS 235 of 244 trades start as in Python and all of those end at the same price. TradingView's editor shows no errors; we have not added it to a chart.
- `gold_scalp_dip.pine`: **the current scalping demo**, for 5m. Buys dips and sells jumps in the direction of the 30m and 1h trend, holds while the movement is
  strong, and draws equal highs and lows, CHoCH and trend line breaks. Those signs are recorded on each trade but do not change the trades. **Demo only:** profit
  factor 1.09 over 2009-2026 and in 2024-2026 with the cost limit. In PineTS all 397 trades on 5m since September 2025 are as in Python. Without the limit all 134 trades on 5m and 87 on 15m start as in Python, and all but
  one also close at the same price. TradingView's editor shows no errors; it has not been added to a chart by us.

Both of these skip a trade when spread, commission and slippage of the chosen account are over 8% of the stop distance (`docs/spread_stop_test_results.md`). The setting "Skip when
costs are over this share of the stop" = 0 switches that off. The script uses the account's usual spread; the MT5 bots use the broker's spread at that moment. The editor check was made before this was added.

1. Open a chart of `OANDA:XAUUSD`.
2. Open the Pine Editor, delete the sample code, paste the whole script, then save and choose "Add to chart".
3. Nothing to set. `gold_trend.pine` reads daily bars itself, so it works on 1D and every lower timeframe.
   `gold_breakout.pine` needs 5m or 15m and shows a note on anything above 30m.

Both were run in PineTS, an open-source Pine runner, on the HistData prices used by our backtest:

- Trend, 2009-2026: 140 of 141 trades start on the same day, all with the same exit price. Profit factor 1.49 in
  both when the overnight charge is left out.
- Breakout, June 2025 to November 2026: 157 of 158 trades matched by day, 97% of those with the same exit price.
  With the script's own daily trend line, from August 2025: 148 of 149 matched by day.
- Trend on lower timeframes against 1D, 2009-2026: 1h 141 of 141 trades on the same day, 4h 140 of 141 (the other
  followed a holiday that closed early). 5m from June 2025: 9 of 9.
- Auto version against Python on the same bars: 1D 140 of 141 trades on the same bar, 4h 818 of 819, 1h 3253 of 3255.
  The script has no daily loss limit, so on 5m it takes about 8% more trades than Python.

TradingView first refused the trend script over a date format, now fixed. The trend script then
compiled there; its later display changes and the breakout script have only run in PineTS.

## The dashboard and the marks

By default the dashboard has four items: what to do now, entry, stop loss, and the last trade with why it closed. Charts that
failed our tests (30 minutes and below) say CAUTION instead of a buy or sell instruction. Point at a BUY, SELL or EXIT mark to
see its price, result and close reason.

The script's settings have three sections:

- **DASHBOARD:** a switch for each item, plus position, items in a row, text size, background opacity and colors. Extra items are
  off by default: last trade prices, exit rule, stop moves, trend, open trade profit, today's profit, risk and lot size, our test
  result, and instructions in words. Caution on charts that failed our tests always shows while the dashboard is on.
- **CHART MARKS AND LINES:** marks, past trades, prices, close reasons, opacity, lines and current prices.
- **TRADING RULES:** the only section that changes the trades.

Profit and today's result are the script's own test trades, updated when a candle closes, not your broker account.

TradingView adds its own arrows and size numbers, and a script cannot turn those off. In the script's settings, Style tab, untick
"Trades on chart", or only "Quantity".

A strategy runs only when a candle closes, so a trade filled inside a candle shows there after that candle closes. An order already
placed at the broker fills by itself. `gold_trend_auto.pine` also closes the day at +3%; the "Exit rule" item shows that price.

## The scalping script

Choose the account under YOUR ACCOUNT. It sets the lot size on the dashboard and the safety stops; "My own numbers" takes any other
account. If the smallest lot risks more than your limit, the dashboard says TOO BIG. `docs/account_check.md` has the tests behind the defaults.

- The safety stops follow the script's own test trades. It cannot see your broker account, so watch the real limits there.
- Trades on the chart are charged $0.50 an ounce in all, whichever account is chosen, because a script cannot change that by itself.
- In PineTS, 138 of 138 trades on 5m (from August 2025) and 354 of 354 on 15m (from October 2023) start on the same candle as in Python;
  135 and 349 also have the same exit. The rest are price gaps and early holiday closes, where the script holds until trading resumes.
- It has not been run in TradingView by us.

## If the drawings do not move with the candles

Remove the strategy from the chart and add it again. TradingView reads the overlay setting only when a script is
first added. Do not set `scale` in the script: that gives it a separate price scale.

## What a script cannot set

The chart's symbol and timeframe, and TradingView's own trade marks and their quantity text. Weekly and monthly
charts show a note and take no trades.

## Why TradingView shows different numbers

- **Overnight charge:** TradingView does not charge it. Our backtest does (6% a year for buys, a guess), and that
  takes the trend profit factor from 1.49 down to 1.22.
- **Prices:** OANDA's prices differ slightly from HistData's, so some entries will appear or disappear.
- **History:** a free account loads about 5,000 intraday bars, which is under a month on 5m.
- **Inside a bar:** a daily bar does not say whether the high or the low came first; TradingView assumes an order.
- **Early closes:** on holidays the breakout closes at the next open, not at the end of the session.
- **Account size:** the scripts start with 1,000,000 so small sizes are not rounded away. Read percentages, not dollars.
