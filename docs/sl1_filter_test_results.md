# Results: ADX, DI and RSI at SL1

Plan: [sl1_filter_test_plan.md](sl1_filter_test_plan.md). Run: `python -m goldbot.levels_filter results.csv`. **0 of 20 new combinations passed**, 339 tries in all.
Skipping when ADX and the DI lines are against the trade (`di`), with TP2, did better than the plain SL1 rule in both periods, so it goes into the demo as planned beforehand.
It still loses a little after costs over 2009-2026.

## 15m, BrightFunded costs, 0.25% risk

| Entry at SL1 | Out at | Trades a week | Won | PF 2009-2018 | PF 2019-2026 | PF 2024-2026 | PF 2026 |
|---|---|---|---|---|---|---|---|
| plain | TP2 | 4.8 | 26% | 0.83 | 0.90 | 0.89 | 1.06 |
| **no trade when ADX and DI are against it** | **TP2** | **2.1** | **28%** | **0.96** | **0.90** | **0.97** | **1.08** |
| RSI cross near SL1 | TP2 | 2.7 | 29% | 0.87 | 0.86 | 0.92 | 1.20 |
| RSI cross, and ADX and DI not against it | TP2 | 0.9 | 30% | 0.85 | 0.77 | 0.80 | 1.34 |
| plain | TP1 | 5.6 | 34% | 0.79 | 0.86 | 0.88 | 0.89 |
| no trade when ADX and DI are against it | TP1 | 2.3 | 36% | 0.88 | 0.89 | 0.88 | 0.97 |
| no trade when ADX and DI are against it | TP1, or TP2 if ADX and DI support it | 2.3 | 36% | 0.90 | 0.88 | 0.85 | 1.03 |

Exact values for 2019-2026 with TP2: plain 0.897, filtered 0.903. The filter's gain is mostly in 2009-2018. On 5m every version stays below 0.85 in both long periods.
Before costs the filtered rule has PF 1.05 over all years (t 1.0), the plain rule 0.97.

## What each filter leaves out

The plain rule's own trades, 15m, TP2, 2009-2026: 3,154 losses beyond SL2 and 1,130 winners.

| Filter | Losses left out | Winners left out |
|---|---|---|
| ADX and DI | 2,129 (68%) | 731 (65%) |
| RSI cross | 1,562 (50%) | 467 (41%) |
| Both | 2,652 (84%) | 900 (80%) |

So a filter removes about as many winners as losses, in proportion. The RSI cross removes a better mix, but it enters later at a worse price, and smaller wins take that back.

## LuxAlgo's own signals on Uday's 15m chart, 3 Jul to 29 Dec 2026, $0.48 costs

| Entry at SL1, out at TP2 | Trades | Won | PF | Total |
|---|---|---|---|---|
| plain | 132 | 32% | 1.23 | +5.3% |
| ADX and DI filter | 65 | 37% | 1.55 | +5.8% |
| RSI cross | 88 | 33% | 1.17 | +2.5% |
| both | 28 | 25% | 0.60 | -2.2% |

Of the plain rule's 90 losses the ADX and DI filter leaves out 60, and of its 42 winners 21. This is the same kind half-year as before, and 65 trades are few.
Our ADX, DI and RSI equal the chart's values except for 97 candles after a gap in the read data around 18 December.
