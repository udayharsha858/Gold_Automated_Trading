# Test plan: a scalping rule for 5m and 15m, second round

Written and committed before any result was seen. Earlier rounds lost to costs and weak entries, so this one takes few trades, only
in the busiest hours, only with the bigger trend, with stops large enough that costs are a small part of the risk.

**Size.** D is the 20-day average daily range (true range) up to the day before. The stop is 0.25 D, about $20 at late 2026 volatility.

**Hours** (New York): 03:00-06:00 and 08:00-12:00. At most one entry in each, so two a day. Everything closes by 16:30.

**Direction.** Buys only when the last finished 4h candle is above a 3 ATR trailing stop and above its 200-candle EMA. Sells mirrored.
This filter comes from the LuxAlgo study.

**Entries**, buy side shown. "Market" means the open after the candle closes.

| Entry | Rule |
|---|---|
| `day_break` | Market: candle closes above the highest price of the day so far |
| `open_range` | Market: candle closes above the range of the first 30 minutes of the window |
| `sweep` | Market: candle goes below the previous 20-candle low and closes back above it |
| `pullback_limit` | EMA 20 above EMA 50: buy limit at EMA 20, moved at each candle close |
| `dip_limit` | Buy limit 0.15 D below the window's opening price |

A buy limit counts as filled only if price trades at least $0.05 past the point where the ask reaches it. If the stop is also touched
in the fill minute, the stop counts, and no target counts in that minute.

`random` is a control: a random candle in each window, in the same direction.

**Exits**

- `plain`: stop 0.25 D, target 0.50 D.
- `movement` (Uday's idea), judged at each candle close: once a close is 0.5 R in profit, a close back across EMA 20 closes the trade
  ("movement faded"). Once a close is 1 R in profit, the stop goes to at least entry + 0.50 and follows 1 R behind the best close. No target.

5 entries x 2 exits x 2 charts = 20 combinations; with the 111 before, 131 tries.

**Costs per ounce:** `oanda` $0.13 spread and $0.10 slippage per market or stop fill; `usual` $0.30 and $0.10; `double` $0.60 and $0.20.
Limit fills have no slippage. Risk 0.5% a trade, 2% daily loss stop, 3% daily profit cap. Followed on 1-minute prices.

**To pass**, both: 2009-08 to 2018-12 with profit factor at least 1.10 at usual costs, above 1.00 at double, 300 trades, t at least 3.4;
2019-01 to 2026-11 with 1.10, 1.00 and t at least 1.7. 2024-2026 and 2026 alone are shown but choose nothing.

**If nothing passes**, the script uses the entry and exit whose weaker period (of the two above) has the highest profit factor at usual
costs, averaged over 5m and 15m. It is then labelled demo only, with its real result.
