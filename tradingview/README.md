# See the strategies in TradingView

1. Open a chart of `OANDA:XAUUSD`.
2. Open the Pine Editor, delete the sample code, paste the whole script, then save and choose "Add to chart".
3. Use 1D for `gold_trend.pine` and 5m for `gold_breakout.pine`.

Both were run in PineTS, an open-source Pine runner, on the HistData prices used by our backtest:

- Trend, 2009-2026: 140 of 141 trades start on the same day, all with the same exit price. Profit factor 1.49 in
  both when the overnight charge is left out.
- Breakout, June 2025 to November 2026: 157 of 158 trades matched by day, 97% of those with the same exit price.
  The daily trend was supplied to the script in this test, so its `request.security` line has not been tested.

TradingView first refused the trend script over a date format, now fixed. The trend script then
compiled there; its later display changes and the breakout script have only run in PineTS.

## If the drawings do not move with the candles

Remove the strategy from the chart and add it again. TradingView reads the overlay setting only when a script is
first added. Do not set `scale` in the script: that gives it a separate price scale.

## Why TradingView shows different numbers

- **Overnight charge:** TradingView does not charge it. Our backtest does (6% a year for buys, a guess), and that
  takes the trend profit factor from 1.49 down to 1.22.
- **Prices:** OANDA's prices differ slightly from HistData's, so some entries will appear or disappear.
- **History:** a free account loads about 5,000 intraday bars, which is under a month on 5m.
- **Inside a bar:** a daily bar does not say whether the high or the low came first; TradingView assumes an order.
- **Early closes:** on holidays the breakout closes at the next open, not at the end of the session.
- **Account size:** the scripts start with 1,000,000 so small sizes are not rounded away. Read percentages, not dollars.
