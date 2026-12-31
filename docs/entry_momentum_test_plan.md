# Test plan: trend and momentum before a trade opens

Written and committed before the run. Uday (31 Dec 2026): before a trade opens, the bot should check both trend and momentum, watching them all the time, so that the entry is clear. Test only.

**Base:** v1.50. Both demo rules as in v1.30, with 15m SL1 trades against the 30m and 1h trend at 0.25% risk instead of 0.5%. 8% cost limit, one gold trade at a time, BrightFunded costs, data to 13 November 2026.

**What the bots check already:** 5m Dip: 30m and 1h must both point with the trade. 15m SL1: no order while ADX and DI are against the trade, and half risk while 30m and 1h are against it. Momentum before the entry is new.

**Momentum** is RSI(14) on the bot's own chart, seen from the trade's side (100 - RSI for a sell), at finished candles, as in the last test.

- **Strongly against:** below 30, the usual limit.
- **Turned our way:** above its value at the start (the candle in which price touched SL1, or the 5m signal candle).

**Trend strong:** 30m and 1h point the same way, both with ADX(14) of 22 or more.

| Version | 15m SL1 | 5m Dip |
|---|---|---|
| momentum | the waiting order is taken away while momentum is strongly against it and comes back after that. If price touches SL1 meanwhile, the signal is dropped | no trade if momentum is strongly against it at the signal |
| both | the order is taken away only while momentum is strongly against it and the trend is strong against it too | trade only if momentum is not strongly against it and the trend is strong |
| wait | no waiting order. After price touches SL1, buy or sell at the open after the first later candle at which momentum has turned our way and ADX and DI are not against the trade. Given up when price reaches TP1 or the stop level first, or after five trading days. Stop and TP2 stay where they were; the 8% cost limit is checked again on the new distance | after the signal, enter at the open after the first of the next 12 candles at which momentum has turned our way and 30m and 1h still point with the trade. Stop from that candle, as always |

Each version is run for each bot alone and for both bots together with the same version in both. 3 x 2 = 6 new tries.

**Reported first:** deepest fall, longest run of losses, worst month, challenge accounts at 0.5% risk (as in `managed_against_test_plan.md`), then profit factor and total, for 2009-2021, 2022-2026 and 2026. Also the average result of the present trades that
"momentum" and "both" leave out, against those they keep, with the t of the difference. Fewer trades always make falls smaller, so a good check must leave out worse trades than it keeps.

**Worth proposing** if, against v1.50 with both bots, in both 2009-2021 and 2022-2026 the deepest fall and the worst month are smaller and total divided by deepest fall is higher, and fewer accounts fail over all years.
No limit will be tuned afterwards. After about 400 rules on these prices, a t under about 3 is no proof: a pass is a reason for a demo only.
