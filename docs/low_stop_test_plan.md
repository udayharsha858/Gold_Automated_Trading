# Test plan: stop below the previous low

Written and committed before the run. Uday (31 Dec 2026): a Trend buy at 3558.79 was stopped at 3549.40 and price then turned within about $1. They would have put the stop below the
previous low, at 3545.50. Does that work better over the past data? The mirror for sells is above the previous high.

Rule: Trend (5m, `dip` entry, `move` exit) as in the demo, 2009 to 13 November 2026. Only the stop changes. Entry, movement exit, the point where the stop moves to the entry, and
BrightFunded costs ($0.28 spread and commission, $0.10 slippage per market or stop fill) stay. The lot is sized to the new stop, so a full loss is always 0.25%. A trade whose cost of
$0.48 is over 8% of its own stop distance is skipped, so a stop must be at least $6.00 away.

"Previous low" can mean more than one thing. Everything uses only candles finished at the signal. Room below the low is a quarter of ATR 14.

| Version | Stop for a buy |
|---|---|
| now | 2.5 x ATR 200 below the entry |
| candle | below the signal candle's low |
| swing | below the last swing low (lowest of 11 candles, 5 each side) that is under the signal candle's low, within 100 candles; the present stop if there is none |
| further | the present stop or the swing stop, whichever is further away (Uday's trade: their level was further) |

`swing` is the main reading. Three new tries, so 362 in all on this data. Reported by period: trades, wins, average loss in dollars, profit factor, total; and on the signals taken by both
`now` and the new version, how many losing stops are avoided, how many of those then won, and the average difference per trade with its t.

A version is worth proposing for the demo if its profit factor is higher than `now` in both 2009-2018 and 2019-2026, and the difference per trade is positive in both. After this many tries
a t under about 3 is not evidence of a real improvement. To check the swing definition is not a lucky or unlucky pick, 3 and 8 candles each side are shown for information only.
