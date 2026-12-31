# Results: managing the 15m SL1 trades that go against the trend

Plan: `docs/managed_against_test_plan.md`, committed before the run. Code: `goldbot/managed_against.py`. BrightFunded costs, 8% cost limit, 0.5% risk without compounding, data to 13 November 2026.

**Closing early did not make the falls smaller. Taking these trades with half the risk (0.25%) did, at almost the same profit.** It is the only version that meets the plan's conditions.
Every early exit made the losses smaller, but the wins shrank more.

## Both bots together, one trade at a time, 2022-2026

| Version (trades against the trend) | Deepest fall | Worst month | Losses in a row | Average loss | PF | Total |
|---|---|---|---|---|---|---|
| v1.30: hold to TP2 | 16.5% | -4.8% | 15 | 1.01 R | 1.09 | +24.6% |
| v1.40: not taken | 13.2% | -6.0% | 16 | 1.00 R | 1.07 | +13.4% |
| cut: movement weak, trend strong, close | 21.8% | -5.6% | 15 | 0.95 R | 1.02 | +4.6% |
| half: the same, close half, then breakeven | 21.8% | -5.7% | 15 | 0.96 R | 1.02 | +4.1% |
| full rule: cut, and 1:1 unless movement strong and trend weaker | 19.9% | -3.8% | 15 | 0.95 R | 1.02 | +4.8% |
| 1:1 only | 20.3% | -4.9% | 15 | 1.01 R | 1.03 | +7.9% |
| movement only: cut without the trend | 20.9% | -6.5% | 15 | 0.91 R | 1.02 | +5.0% |
| **half risk: 0.25%, hold to TP2** | **10.6%** | **-3.6%** | 15 | 0.84 R | 1.11 | **+24.5%** |

## Both bots, the other periods

| Version | 2026: fall | Worst month | In a row | Total | 2009-2021: fall | Worst month | In a row | Total |
|---|---|---|---|---|---|---|---|---|
| v1.30 | 9.4% | -4.5% | 8 | +15.9% | 15.1% | -5.5% | 16 | +6.1% |
| v1.40 | 7.9% | -3.8% | 5 | +10.8% | 15.0% | -3.5% | 11 | +8.9% |
| cut | 10.7% | -5.6% | 6 | +8.0% | 16.6% | -5.1% | 19 | +3.8% |
| half | 9.1% | -5.7% | 6 | +6.7% | 15.4% | -4.5% | 9 | +8.6% |
| full rule | 10.9% | -3.8% | 6 | +11.4% | 20.0% | -4.5% | 12 | -3.3% |
| 1:1 only | 11.3% | -4.9% | 8 | +12.5% | 20.9% | -3.8% | 9 | +2.2% |
| movement only | 9.9% | -4.8% | 6 | +10.4% | 21.2% | -4.7% | 19 | -2.3% |
| **half risk** | 7.9% | -3.6% | 8 | +14.6% | 13.8% | -3.8% | 16 | +8.4% |

A run of losses counts results worse than -0.1 R. "Half" ends a run at breakeven, but its longest run without a real win in 2009-2021 is 21.

## Challenge accounts at 0.5% risk

201 accounts, one opened every 21 trading days since August 2009, each followed for up to a year. Limits: the firm's 4% a day and 8% in total. They overlap, so they are far fewer than 201 independent tries.

| Version, both bots | All: failed | Passed +8% | Still open | Started 2022-2026 (48): failed | Passed |
|---|---|---|---|---|---|
| v1.30 | 18 | 34 | 149 | 14 | 15 |
| v1.40 | 18 | 24 | 159 | 17 | 14 |
| cut | 21 | 13 | 167 | 18 | 11 |
| half | 16 | 20 | 165 | 15 | 11 |
| full rule | 26 | 12 | 163 | 21 | 10 |
| 1:1 only | 25 | 21 | 155 | 18 | 11 |
| movement only | 24 | 12 | 165 | 19 | 12 |
| **half risk** | **7** | **37** | 157 | **6** | **17** |

With the bots' own stops (3% a day, 6% in total) no account is lost, but the bot stops for good in 30 (v1.30), 29 (v1.40), 43 (cut), 33 (half), 40 (full rule), 42 (1:1), 41 (movement only) and 23 (half risk) of 201.

## Why closing early does not help

The same entries against the trend, 2009-2026, "cut" against v1.30: 145 of 308 losses became smaller (on average to -0.14 R), which saved 125 R. But 61 of 120 TP2 wins were closed early too,
18 of them at a loss, which cost 140 R. These trades often go against us first and turn later, and the rule cannot tell the two kinds apart.

These trades earn about nothing in total (PF 0.99 over all years, 1.03 since 2022). So halving their size costs almost no profit, and their part of every fall halves.

## The open demo trade (17:05 broker time, -$79.17 at 3590.95)

It was 0.34 R against us. Since 2022, 235 of the 258 trades against the trend were at least that far down at some point, and 52 of them (22%) still reached TP2. Holding from there gave about -0.2 R on average; closing there gives about -0.36 R with costs.

## How far to trust this

- "Half risk" was one of the simple versions beside Uday's rule. It passes because it risks less where there is no gain, not because it predicts anything.
- Losing runs stay as long as before (15 in a row since 2022). They cost less.
- SL1 alone shows the same: 2022-2026 fall 12.3% to 8.3%, total +13.5% to +11.9%.
- About 390 rules have been tried on these prices. The bots as a whole are still not proven.
