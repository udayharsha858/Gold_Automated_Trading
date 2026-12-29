# Test plan: moving the stop by the spread

Written and committed before the run. Uday (29 Dec 2026): work out the spread before the trade and put the stop further away by that much, so the spread
alone does not hit it. The lot size gets smaller, so a full loss stays 0.25%.

**What the present rules already do.** A buy's stop is hit by the bid and a sell's by the ask. The test uses bid prices and the bots place a sell's stop one spread higher, so the
spread alone does not hit a stop today either. The row `no allowance` shows what would happen without that.

Rules: Trend (5m) and SL1 with ADX 25 (15m), as in the demo. Costs as before: $0.28 spread and commission, $0.10 slippage for each market or stop fill.

| Version | Change |
|---|---|
| now | none |
| no allowance | a sell's stop $0.20 closer (for information, not a candidate) |
| + spread | every stop $0.20 further away |
| + all costs | every stop $0.48 further away |
| skip | no trade if $0.48 is more than 8% of the stop distance, so the stop must be at least $6.00 |

The point where the Trend rule moves its stop to the entry stays the same. Reported for 2022-2026 and 2009-2026: losing stop hits of the present rule that the wider stop avoids, wins,
average loss, profit factor. Candidates: 3 x 2 rules = 6, so 359 tries in all. A version is worth proposing for the demo if its profit factor is higher in both 2009-2018 and
2019-2026. The skip rule was suggested after seeing that 2022 and 2023 lost to costs, so its result there is not a clean test.
