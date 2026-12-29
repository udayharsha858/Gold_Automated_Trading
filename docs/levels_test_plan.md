# Test plan: Uday's SL1, SL2, TP1, TP2 pattern

Written and committed before the run. Uday (29 Dec 2026): after a LuxAlgo signal price often comes close to SL1 or touches it, turns, reaches TP1, and
TP2 if the trend continues, so the real stop belongs beyond SL2.

**Levels**, measured on Uday's layout: with D = 2.5 x ATR(200), SL1 and TP1 are 1 D from the signal candle's close, SL2 and TP2 are 2 D.
Stop in every test: 2.1 D, just beyond SL2.

**Entries:** `market` at the signal; `near` waits for 0.8 D towards SL1; `touch` waits for SL1. A waiting order is dropped when TP1 comes first or the day ends.
**Exits:** `tp1`; `tp2`; `hold`: at TP1 the stop goes to entry plus costs, then out at TP2, or at a candle close where Trend Catcher moves against the trade.

**Part 1, LuxAlgo's own signals and levels** from the layout (5m from 2 Nov, 15m from 1 Jul 2026), all hours, no closing at the end of the day.
Inside a candle the stop is assumed to come first.

**Part 2, our version, 2009-2026,** 5m and 15m, for `lux` (every signal) and `dip` (signals with the 30m and 1h trend) from
`luxalgo_layout_test_plan.md`. Hours, costs, five trades a day and the 16:30 close as there. Random entries with the trend are the yardstick.
2 x 3 x 3 x 2 = 36 combinations, 283 tries in all. Pass mark as before.

**What luck gives.** If price had no direction, a market entry with target 1 D and stop 2.1 D would win 2.1 / 3.1 = 68% of the time, and lose about
twice as much as it wins. After a touch of SL1, TP1 would come before 2.1 D in 1.1 / 3.1 = 35% of cases. After TP1, TP2 would come before entry in
50%. The pattern is worth something only as far as it beats these numbers and the costs.

**Added after seeing parts 1 and 2, before running it:** part 1 had no trading hours and no close at 16:30, and there waiting for SL1 on 15m with TP2 made a
little (131 trades, PF 1.20). So part 2 is repeated the same way: all hours, held up to five trading days, no daily trade limit. 36 more, 319 tries in all.
