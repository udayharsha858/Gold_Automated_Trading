# Test plan: the LuxAlgo layout as entries, 3 to 5 trades a day

Written and committed before any of these rules were run on the 2009-2026 prices.

## What was measured first

On the user's own TradingView layout (XAUUSD, OANDA), the values that the indicators show in TradingView's table view were compared
with the prices beside them: 11,128 candles on 5m (2 Nov to 29 Dec 2026) and 11,779 on 15m (1 Jul to 29 Dec 2026). No LuxAlgo source
code was seen. The rules below are our own approximations of what the values do; "match" is the share of LuxAlgo's signals with one of
ours within two candles, then the share of ours with one of LuxAlgo's.

| Part | What it does | Our version | Match |
|---|---|---|---|
| Contrarian signal | fires against a fast push away from the recent average | close crosses 1.17 ATR(14) from the 7 EMA | 62% / 54% (5m), 67% / 60% (15m) |
| Exit cross | takes the bounce: only after a signal went the right way | gain of 1.5 ATR(14) since the signal and RSI back past 50 | 74% / 48%, 77% / 47% |
| Signal stop | 2.5 x ATR(200) from the signal's close | the same | exact |
| Trend Tracer | a line that moves only when price is far enough from it | moves to stay 2.5 ATR(200) from the close | 0.6 ATR apart on average |
| Trend Catcher | the same, faster | 1.75 ATR(14) | 0.8 ATR apart |
| Smart Trail | trailing stop | 4 ATR(14) trail | same side 86% of the time |
| Structure (CHoCH) | close past a swing of 8 against the last break | `structure()` in `goldbot/confluence.py` | not in the table, not measured |

## Rules

Charts 5m and 15m. "Trend" is the direction 30m and 1h agree on (`way` in `goldbot/confluence.py`). Entries at the next minute's open after
a candle closes between 03:00 and 12:00 New York, one trade at a time, at most five a day, closed at 16:30.

Entries:
1. `lux`: every contrarian signal, trend ignored.
2. `dip`: contrarian signals in the direction of the trend.
3. `push`: the opposite, going with the push when it is in the direction of the trend.
4. `turn`: Trend Catcher turns into the trend while Trend Tracer already points that way.
5. `all`: any of `dip`, `turn`, CHoCH and a close past the day's high or low, all in the direction of the trend.
6. `random`: a random candle each hour on average, in the direction of the trend, as the yardstick.

Exits, stop always 2.5 ATR(200):
1. `move`: no target. After +1 stop distance the stop goes to entry plus costs. In profit beyond costs, close at the first candle close where
   Trend Catcher moves against the trade, or RSI falls back past 50 after reaching 55. A losing trade is left to its stop.
2. `cross`: the exit cross above.
3. `target`: 1.5 x the stop, not before 60 seconds.
4. `tracer`: close when Trend Tracer turns against the trade, in profit or not.

6 x 4 x 2 = 48 combinations, 223 tries in all. Costs as before: BrightFunded $0.28 spread with commission plus $0.10 slippage per market or stop fill.

Pass: profit factor at least 1.10 at these costs and above 1 at double costs in both 2009-2018 and 2019-2026, t at least 3.4 and 1.7, 300 trades,
and better than `random` with the same exit. Then, for the best two by the weaker period: share of days at +2% and +3%, and one-phase
BrightFunded accounts (+8% target, 4% daily and 8% total loss) at 0.25%, 0.5%, 1% and 2% risk.
