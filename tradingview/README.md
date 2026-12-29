# See the strategies in TradingView

- `gold_trend_auto.pine`: trend rules on the chart's own timeframe. Changing the timeframe changes the signals.
- `gold_trend.pine`: daily signals on every chart. The MT5 bot follows this one.
- `gold_breakout.pine`: the session breakout, for comparison.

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

## The dashboard

It sits at the bottom of the chart: what to do now, entry price, stop loss, the last trade and the next step. A
strategy runs only when a candle closes, so a trade filled inside a candle shows there after that candle closes. An
order already placed at the broker fills by itself.

`gold_trend_auto.pine` also closes the day at +3%. The dashboard shows that price under EXIT.

The last trade also says why it closed, on the dashboard and on its label: stop loss hit, moved stop hit, day profit limit
reached, and in the breakout script target reached, stop at entry hit or end of session.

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
