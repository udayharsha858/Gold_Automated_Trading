# Test plan: equal highs and lows, CHoCH, pullback to a Fibonacci level, volume

Written and committed before the run. Uday's idea (31 Dec 2026): when there is an EQH or EQL and then a CHoCH, enter on the pullback at a
Fibonacci level, after checking the volume of the pullback. Charts 5m and 15m. The buy is described; the sell is its mirror with an EQH.

1. **EQL:** two swing lows (3 candles each side) within 0.1 ATR(14) of each other.
2. **CHoCH:** a close above the last swing high (8 candles each side) after a break down (`structure`).
3. **The move:** from the lowest low since that swing high to the highest high so far. The high is updated at each candle close.
4. **Entry:** a limit order at the Fibonacci level of the move, on the first touch within 24 candles of the CHoCH, 3 am to 12 pm New York.
   A CHoCH the other way ends the setup.
5. **Stop** 0.1 ATR beyond the start of the move. **Target** the 1.272 extension of the move. Flat at 16:30 New York.
6. **Volume:** the finished candles since the top have a lower average volume than the candles of the move. If the first touch fails this, no trade.

Versions:
- Setup: `eq` (an EQL formed or was swept in the last 48 candles before the CHoCH), `swept` (it was swept in that time), and as a yardstick
  `choch` (no EQL needed). If `eq` is not better than `choch`, the equal lows add nothing.
- Fibonacci level: 0.5 and 0.618.
- Trend: any, or only on the side where 30m and 1h agree.
- Volume check: off and on. The price data has no volume, so this part covers only the period for which volume data can be had, with "off" repeated on that same period.

3 x 2 x 2 x 2 charts = 24, and 24 more with volume. With 362 tries before, 410 in all.

One trade at a time, five a day at most, BrightFunded costs, 0.5% risk. As in the demo bots, trades whose cost ($0.48) is over 8% of the stop are
skipped; the results without that skip are shown too.

**Pass:** at least 100 trades, PF at least 1.10 in both 2009-2021 and 2022-2026, above 1 at double costs, t at least 3.4 over all years, and better than `choch`.

**Second question, the present demo bots:** Trend and SL1 trades split by whether an EQL (EQH for a sell) was swept in the last 12 candles before the signal,
and whether one stands on the chart. This is a description, not a new rule; 2 bots x 2 splits, 414 in all.
