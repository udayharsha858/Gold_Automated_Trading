# Test plan: managing the 15m SL1 trades that go against the trend

Written and committed before the run. Uday (31 Dec 2026): keep the trades against the 30m and 1h trend, but watch the trend and the movement while they are open. Hold while movement is strong and the trend
gets weaker, at least to 1:1. If movement gets weak while the trend stays strong, close, or close half and go for breakeven. A smaller profit is fine if the large losses go away.
Test only.

**Which trades:** SL1 trades with the 30m and 1h trend both against them at the last finished candle before the entry. All others hold to TP2 as now. Entries do not change.

**Measured at every finished 15m candle** (R = the trade's first risk):

| Word | Meaning |
|---|---|
| Movement weak | price moved against the trade over the last hour (4 candles). Checked from one hour after the entry on, because an SL1 entry always starts with movement against it |
| Movement strong | price moved in the trade's direction by at least 1 ATR(14) of the 15m chart over the last hour, or since the entry if that is shorter |
| Trend strong | 30m and 1h both still point against the trade, both with ADX(14) of 22 or more (the limit used in our earlier tests) |

| Version | Rule for trades against the trend |
|---|---|
| v1.30 | hold to TP2 (the demo now) |
| v1.40 | do not take them (order taken away while the trend is against it) |
| cut | movement weak and trend strong: close, in profit or loss |
| half | the same moment: close half. If the trade is in profit the stop goes to breakeven; if it is in loss the stop stays and the other half leaves at breakeven when price comes back |
| full rule | cut, and at +1 R: hold on to TP2 only if movement is strong and the trend is no longer strong, otherwise close there |

To see where any gain comes from, three simple versions beside them: **1:1 only** (close at +1 R, nothing else), **movement only** (cut without looking at the trend) and **half risk** (0.25% on these trades, held to TP2).
Six new tries. Breakeven is the entry plus $0.50. Closing at a candle's end pays slippage, closing at +1 R is a limit order.

**Reported first:** deepest fall, longest run of losses (worse than -0.1 R), longest run without a real win, average loss, worst month, and challenge accounts at 0.5% risk. Then profit factor and total. For 2009-2021, 2022-2026
and 2026, for SL1 alone and for both bots with one trade at a time.
Challenge accounts: one opened every 21 trading days since August 2009 and followed for at most a year (252 trading days), +8% passes, the firm's 4% daily and 8% total limits fail it; and the same with the bots' own stops (3%, 6%).

**A version is worth proposing** if, against v1.30 with both bots, in both 2009-2021 and 2022-2026 the deepest fall and the worst month are smaller, and fewer accounts fail over all years. The total may be lower, but must stay above zero in 2022-2026.
It must also beat "half risk" on total divided by deepest fall in 2022-2026, since risking less always makes falls smaller and needs no rule.
No limit will be tuned afterwards. About 390 rules have been tried on these prices, so a pass is a reason for a demo, not proof.

## Added after the first run: measured from the start of the trade

Uday added while the first results were being written up: movement and trend must both be measured from the start of the trade and at every candle after it. The versions above looked at the trend from the start, but at movement only after an hour.
Two more versions, written down before they are run. The start is the close of the 15m candle in which the trade opened. At every candle after it:

- **Movement weaker than at the start:** RSI(14) of the 15m chart, seen from the trade's side (100 - RSI for a sell), is below its value at the start.
- **Trend at least as strong as at the start:** 30m and 1h still both point against the trade, and the average of their ADX(14) is not below its value at the start.

| Version | When both are true |
|---|---|
| from start | close |
| from start, half | close half, the rest as in "half" |

Otherwise the trade is held to TP2 or the stop. Same reports, same conditions. Eight new tries in all.

## Added after the second run: the same rule for all trades

Uday then asked to use the same rule for trades with the trend too, not only against it. The "from start" results for trades against the trend were known when this was written; nothing below had been run.

The trend now needs a side. Its score is the average ADX of 30m and 1h, plus if both point with the trade, minus if both point against it, and 0 if they disagree or are unclear.
**The trend got worse for the trade** if the score is below its value at the start; if the trend is against the trade, an unchanged score counts too. For trades against the trend this is exactly the rule already tested.
**Close when movement (RSI) is weaker than at the start and the trend got worse.**

| Version | 15m SL1 bot | 5m Dip bot |
|---|---|---|
| all | every trade: close | now |
| all, half | every trade: close half, the rest as in "half" | now |
| 5m added | now | the rule is added to its present exits, on the 5m chart's RSI |
| 5m instead | now | the rule replaces its "movement weak" exit; the stop, the stop moved to the entry at +1 R and the close at the end of the day stay |

Four more tries, twelve in all here. SL1 results are also shown apart for trades with, against and without a clear trend. Same reports and conditions as above.
