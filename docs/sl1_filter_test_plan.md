# Test plan: ADX, DI and RSI at SL1

Written and committed before the run. Uday (29 Dec 2026): some SL1 entries run on to SL2. At SL1, do not buy while ADX and the DI lines support the sell
side. When the RSI crosses its average near SL1, a reversal is likely, so enter there. Target TP1, and wait for TP2 if the trend supports it.

**Settings read from Uday's layout:** "ADX and DI for v4", length 14, level 22 (its ADX is a 14-candle simple average of DX). RSI 14 on the close with a
14-candle simple average. All from finished candles of the chart's own timeframe.

**Base:** the plain SL1 rule of `levels_test_plan.md`: every signal, all hours, 15m (the demo) and 5m, stop 2.1 D, one signal at a time, at most five trading days. Buys below; sells mirror.

| Entry | Rule |
|---|---|
| `plain` | Buy when price touches SL1 |
| `di` | The same, but no trade if -DI is above +DI and ADX is 22 or more in the last finished candle. The signal is then dropped |
| `cross` | After the touch, wait for a candle where the RSI crosses above its average and the close is no more than 0.5 D above SL1. Buy at the next open, whatever the DI lines say |
| `cross_di` | `cross`, but only when -DI is not above +DI with ADX 22 or more in that candle. Otherwise wait for the next cross |

The wait for a cross ends when price reaches TP1, or 2.1 D (the stop), or after five trading days.

**Exits:** `tp1`; `tp2`; `trend`: at TP1, close unless +DI is above -DI and ADX is 22 or more in the last finished candle; then hold for TP2 with the stop at the entry plus costs.

New combinations: 4 entries x 3 exits x 2 charts, less the 4 already tested = 20, so 339 tries in all. Pass mark as before.

**Also reported:** the same signals side by side. Of the plain rule's SL2 losses and winners, how many does each filter leave out? A filter helps only if it leaves out a larger share of
the losses than of the winners. Entering later also changes the size of wins and losses, so profit after costs decides.

**For the demo:** a version replaces the plain SL1 rule if, on 15m after BrightFunded costs, its profit factor is higher than the plain TP2 rule's in both 2009-2018 and 2019-2026.
If several are, take the one with the best weaker period. That makes it better than the plain rule, not proven.

**LuxAlgo's own signals:** repeated on the 15m candles that Uday's chart holds, if they can be read again.
