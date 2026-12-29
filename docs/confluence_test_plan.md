# Test plan: Uday's chart features for 5m and 15m, with 30m and 1h confirmation

Written and committed before any result was seen. Uday's TradingView layout for gold on 5m has LuxAlgo Price Action Concepts (internal
structure 8, order blocks 5, equal highs and lows), LuxAlgo Signals & Overlays (contrarian signals with exits, all five overlays),
ADX 14 with a level of 22, and RSI 14 with divergence. The LuxAlgo code is closed. These are our own rules for what the features show, not
LuxAlgo's signals, so a result here says nothing certain about the paid product.

**Direction (Uday's rule).** On both 30m and 1h, the last finished candle is above a 3 ATR trailing stop and above its 50-candle EMA:
buys only. Mirrored for sells. If the two disagree, no trade. ATR is the 20-candle average on 30m and 1h, 14 on the chart.

**Entries**, known at a 5m or 15m candle's close, taken at the next open. Buy side shown.

| Entry | From | Rule |
|---|---|---|
| `contrarian` | Contrarian signal, Reversal Zones | Close back above (50 EMA - 2.5 ATR) after a close below it |
| `divergence` | RSI divergence | Price makes a lower pivot low, RSI 14 a higher one (5 candles each side, 5 to 60 candles apart) |
| `choch` | Internal structure 8 | Close breaks the last 8-candle swing high, the break before it was downward |
| `catcher` | Trend Catcher and ADX | Close crosses above a 2 ATR trailing stop while ADX 14 is at least 22 |
| `eq_sweep` | Equal highs and lows | Two 3-candle swing lows within 0.1 ATR; a candle goes below them and closes back above |
| `day_break` | Best of the last round | Close above the day's high so far |
| `combo` | All of the first five together | The second different one of the first five within 6 candles |

`random` is a control: about one candle an hour, in the same direction.

**Stop**, both exits: 0.25 ATR beyond the lowest low of the last 10 candles, but at least 0.10 and at most 0.25 of the average daily range.

**Exits**

- `target`: 1.5 times the stop distance.
- `lux`: at a candle close 1 R in profit the stop goes to entry + 0.50. Close when the 2 ATR trail turns against the trade, or when a close
  is beyond the opposite reversal zone.

**60-second rule (Uday's).** No target or rule exit in the first minute. The stop loss always works, because holding a trade without a stop
for a minute is a bigger danger; the share of trades stopped inside the first minute is reported.

**Hours** 03:00-12:00 New York, one trade at a time, at most 4 a day, all closed by 16:30.

**Costs per ounce:** `bright` $0.20 spread + $0.08 commission + $0.10 slippage per market or stop fill; `just` $0.10 and $0.10; `double` twice `bright`.
Risk 0.25% a trade, no new trade after -3% on the day, 3% daily profit cap. Followed on 1-minute prices.

7 entries x 2 exits x 2 charts = 28 combinations; with the 131 before, 159 tries.

**To pass**, both: 2009-08 to 2018-12 with profit factor at least 1.10 at `bright`, above 1.00 at `double`, 300 trades, t at least 3.4;
2019-01 to 2026-11 with 1.10, 1.00 and t at least 1.7. 2024-2026 and 2026 alone are shown but choose nothing.
All these years were used before, so even a pass needs new demo data.

**If nothing passes**, the indicator uses the entry and exit whose weaker period has the highest profit factor at `bright` costs, averaged over
5m and 15m, and is labelled demo only with its real result.

## Added after the first 28 results, before running these four

0 of 28 passed. Stops near 0.10 of the daily range and up to four trades a day let costs eat everything. So one more direct question, with no
other change: does Uday's 30m and 1h confirmation work on the shape that lost least in the last round? Exit `wide`: stop 0.25 of the average
daily range, target twice that, one trade in each of 03:00-06:00 and 08:00-12:00 New York, for the entries `day_break` and `combo`, on 5m and 15m.
Same 60-second rule, costs and pass marks. 163 tries in all. The script then uses the best of all 30 non-random entry and exit pairs by the
measure above.

## Added after reading Uday's settings to the end, before running these twelve

The four wide-stop tries did not pass either. The first reading of the settings had stopped before the end. The full reading, and the same layout on
5m, 15m, 30m, 1h and 4h, adds three things not tested yet:

| Entry | From | Rule (buy side) |
|---|---|---|
| `order_block` | Order blocks: length 5, close mitigation | After a close above a 5-candle swing high, the first return to the lowest candle of that move, closing above its low |
| `smart_trail` | Smart Trail | Close crosses above a 3 ATR trailing stop |
| `strong_break` | Trend strength differs by timeframe on Uday's layout | `day_break`, only when ADX 14 is at least 22 on both 30m and 1h |

Exits `target` and `wide`, on 5m and 15m, everything else the same: 12 more, 175 tries in all. The script uses the best of all pairs by the same measure.
