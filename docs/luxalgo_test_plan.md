# Test plan: ideas taken from LuxAlgo's public material

Written and committed before any result was seen. LuxAlgo's paid code is closed. These are our own rules, written from its public
pages, pictures and videos. They are not LuxAlgo's signals, and a result here says nothing certain about the paid product.

7 ideas x 3 charts (15m, 1h, 4h) = 21 combinations. No setting will be changed after seeing results.
Signals are known at a candle's close; entry is at the next open. Buy rules shown, sells mirrored. One trade at a time.
ATR is the 20-candle average true range. "Trend" is the close against its 200-candle EMA.

| Idea | From | Entry | Exit |
|---|---|---|---|
| `trail_flip` | Smart Trail, normal signal | Close crosses above a 3 ATR trailing stop | Close crosses back below the trail |
| `trail_strong` | Strong (+) signal | Same, only when the trend agrees | Same |
| `trail_retest` | Video: Smart Trail retest | Trail is up, candle dips to within 1 ATR of it and closes up | Limit at the reversal zone, or close below the trail |
| `structure` | CHoCH and BOS | Close breaks the last confirmed 5-candle swing high while the last 50-candle swing break was also up | Close breaks the last 5-candle swing low |
| `order_block` | Order Blocks | After such a break, the first return to the lowest candle of the move, closing above that candle's low; trend agrees | Stop 0.25 ATR below the block, target 2 x risk |
| `fvg` | Fair Value Gap | Three-candle gap of at least 0.5 ATR; within 50 candles price returns into it and closes above its bottom; trend agrees | Stop 0.25 ATR below the gap, target 2 x risk |
| `reversal_zone` | Reversal Zones, contrarian | Close back inside after closing more than 3 ATR below the 50-candle average | Stop 2 ATR, limit at the 50-candle average |

`random` is a control, not a candidate: one candle in 20, in the trend direction, with the `trail_flip` exit.

Trades that exit on a close still carry a protective stop 4 ATR away. Trades are followed on 5-minute prices; if one candle touches
both stop and target, the stop counts.

**Costs:** $0.30 spread, $0.10 slippage per market or stop fill, and yearly financing of 6% on buys and 1% on sells for each night held.
All doubled as a stress test. Risk 0.5% a trade.

**To pass**, both of these:

- 2009-08 to 2018-12: profit factor at least 1.10, above 1.00 at double costs, 100 trades or more, t at least 3.3 (111 tries counting the earlier 90).
- 2019-01 to 2026-11: profit factor at least 1.10, above 1.00 at double costs, t at least 1.7.

2026 alone is also shown, not used to choose. All these years have been used in earlier tests, so even a pass would need new demo data.
