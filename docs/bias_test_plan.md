# Test plan: trend bias, equal highs and lows, CHoCH and trend line break together

Written and committed before the run. Uday's idea (29 Dec 2026): take the trend's side, then look at equal highs and lows, CHoCH and whether
a trend line has broken, and trade only when they agree, 3 to 5 times a day. Charts 5m and 15m.

**Bias:** the direction 30m and 1h agree on (`way`). No trade against it, none when they disagree.

**Signs, for a buy (a sell is the mirror):**
- *Sweep:* price dips under two equal lows and closes back above them (`equal_sweep`, lows within 0.1 ATR).
- *CHoCH:* close above the last swing high after a break down (`structure`, swings of 8).
- *Line break:* close above the line through the last two falling swing highs (swings of 5). Each line counts once.

**Entries:**
1. `any`: any one sign on this candle.
2. `two`: a sign on this candle and a different one within the last 12 candles.
3. `three`: a sign on this candle, and all three within the last 24.
4. `sequence`: a sweep first, then CHoCH or a line break within 24 candles.

Hours, one trade at a time, at most five a day, stop (2.5 ATR(200)), costs and the `random` yardstick as in `luxalgo_layout_test_plan.md`.
Exits `move`, `target` and `tracer` from there. 4 x 3 x 2 = 24 combinations, 247 tries in all.

**Pass:** as before: PF at least 1.10 and above 1 at double costs in both 2009-2018 and 2019-2026, t at least 3.4 and 1.7, 300 trades, better than `random`.

**What a good result would prove:** little by itself. With 247 tries on the same prices, one with t near 3 is expected by luck alone somewhere
in the list. Only trades on new prices, on demo, can confirm it.
