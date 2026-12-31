# Test plan: breakeven, closing half and trailing on the 15m SL1 bot

Written and committed before the run. Uday (31 Dec 2026): the 15m bot can lose 15 times in a row. When price is halfway to the target, or at TP1, move the stop to breakeven, or close half,
move the stop to breakeven and let the rest run with a trailing stop. Is that better? Test only.

**Base:** SL1 as in v1.30 alone, 15m, 8% cost limit, BrightFunded costs, 0.5% risk without compounding, data to 13 November 2026. Entries do not change.

| Version | At the trigger | The rest |
|---|---|---|
| now | nothing | stop or TP2 |
| breakeven | stop to breakeven | TP2 |
| half, TP2 | close half, stop to breakeven | TP2 |
| half, trail | close half, stop to breakeven | no target; the stop follows 1 R behind the best price, never below breakeven |

Each with two triggers: **halfway** from the entry to TP2 (about 1.35 R) and **TP1** (about 1.8 R; breakeven at TP1 was run earlier today). That makes 5 new tries.
R is the trade's first risk. Breakeven is the entry plus $0.50, which pays the costs. The first half leaves by a limit order. The moved stop counts from the next minute. Commission goes by lot, so
closing in two parts costs the same. Lots must round to 0.01 (0.13 becomes 0.06 and 0.07), which the test leaves out.

**Reported** for 2009-2021, 2022-2026 and 2026: trades, real wins, trades ending near zero (within 0.1 R) and losses, profit factor, total, deepest fall, longest run of losses, and longest
run without a real win, because a breakeven trade ends a losing run without earning anything.
Also the average difference per trade against now, on the same entries, with its t.

**Better** means a higher total and profit factor than now in both 2009-2021 and 2022-2026. If a version is, the five volume readings of `volume_exit_test_plan.md` are run on top of it. If none is,
the present exit is the best base and the volume test already made on it stands.

**Trend split:** the same trades, grouped by the 30m and 1h trend at the entry: with it, against it, unclear. Uday's open trade is a sell against an uptrend. This is for information: the groups are
not run as separate bots, and leaving a group out would be a new rule that needs new data.
