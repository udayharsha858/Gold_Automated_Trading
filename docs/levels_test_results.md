# Results: Uday's SL1, SL2, TP1, TP2 pattern

Plan: [levels_test_plan.md](levels_test_plan.md). **0 of 72 combinations passed**, 319 tries in all. Run: `python -m goldbot.levels results.csv` (add `all` for all hours).
D is the distance from the signal to SL1. The stop is 2.1 D, just beyond SL2. PF is profit factor (above 1 makes money).

## How often the pattern happens

| | LuxAlgo 5m, 2 Nov to 29 Dec 2026 | LuxAlgo 15m, 1 Jul to 29 Dec 2026 | Our version 5m, 2009-2026 | If price had no direction |
|---|---|---|---|---|
| Signals | 483 | 519 | 68,802 | |
| Touched SL1 before TP1 | 54% | 51% | 49% | 52% |
| Then went to TP1 before SL2 | 36% | 36% | 35% | 35% |
| Then went past SL2 | 64% | 64% | 65% | 65% |
| Any signal: TP1 before SL2 | 65% | 67% | 68% | 68% |
| After TP1, TP2 before the entry price | 52% | 52% | 50% | 50% |

All hours, no closing at the end of the day. **What Uday saw is right:** about two of three signals reach TP1 when the stop is beyond SL2. But that is what
the distances alone give, since the stop is twice as far away as TP1. One loss takes back about two wins.

## LuxAlgo's own signals, after $0.48 an ounce for costs, 0.25% risk

| Entry | Out at | 5m: won, avg win / loss, PF, total | 15m: won, avg win / loss, PF, total |
|---|---|---|---|
| Signal | TP1 | 60%, 0.45 / 1.00, 0.68, -8.5% | 63%, 0.46 / 1.00, 0.78, -5.7% |
| Signal | TP2 | 47%, 0.92 / 1.00, 0.80, -4.7% | 47%, 0.93 / 1.00, 0.84, -3.7% |
| Signal | hold | 62%, 0.52 / 0.99, 0.86, -3.1% | 63%, 0.47 / 0.97, 0.83, -3.6% |
| SL1 touch | TP1 | 31%, 1.72 / 1.00, 0.78, -5.8% | 32%, 1.76 / 1.00, 0.84, -4.0% |
| SL1 touch | TP2 | 25%, 2.60 / 1.00, 0.85, -3.6% | 31%, 2.65 / 1.00, **1.20, +4.6%** |
| SL1 touch | hold | 32%, 1.73 / 1.00, 0.80, -4.6% | 33%, 2.17 / 1.00, 1.08, +1.8% |

One trade at a time. Entering at 0.8 D instead of waiting for the touch gave 0.70 to 0.81 on 5m and 0.79 to 1.10 on 15m.
The +4.6% comes from 131 trades. Our version of the same rule over 2009-2026 has 4,284 trades and PF 0.86, and 1.06 in 2026, so 2026 was a kind year for it.

## Our version over the longer history, BrightFunded costs, every signal

| Entry, out at | 5m PF 2009-2018 / 2019-2026 / 2024-2026 | 15m PF 2009-2018 / 2019-2026 / 2024-2026 |
|---|---|---|
| Signal, TP1 | 0.71 / 0.84 / 0.92 | 0.83 / 0.87 / 0.94 |
| Signal, TP2 | 0.79 / 0.86 / 0.91 | 0.85 / 0.84 / 0.84 |
| Signal, hold | 0.69 / 0.82 / 0.92 | 0.80 / 0.82 / 0.88 |
| SL1 touch, TP1 | 0.70 / 0.83 / 0.89 | 0.79 / 0.83 / 1.03 |
| SL1 touch, TP2 | 0.72 / 0.79 / 0.84 | 0.79 / 0.85 / 0.98 |
| SL1 touch, hold | 0.69 / 0.78 / 0.84 | 0.77 / 0.85 / 1.01 |

- With the 30m and 1h trend (`dip`) the touch entries on 15m reach 1.27 to 1.44 in 2024-2026, but from 114 trades, and 0.75 to 0.87 in 2009-2018.
- Before costs everything sits between 0.94 and 1.07 over all years, no better than random entries (0.98 to 1.09). The levels do not add direction.
- The demo rule (signal with the trend, stop at SL1, movement exit) has PF 1.05 in 2024-2026 on 5m; the best of these with the trend on 5m has 1.00. So the demo keeps its rule.

## Examples from Uday's 5m chart (Indian time)

| Signal | Entry | SL1 | SL2 | TP1 | What happened |
|---|---|---|---|---|---|
| 24 Dec 11:35 AM SELL | 3652.6 | 3661.5 | 3670.4 | 3643.7 | SL1 at 11:50 AM, TP1 at 4:00 PM, then TP2 |
| 28 Dec 5:40 PM BUY | 3594.6 | 3585.4 | 3576.3 | 3603.8 | SL1 at 6:55 PM, TP1 on 29 Dec at 5:00 AM, then TP2 |
| 29 Dec 11:15 AM SELL | 3612.9 | 3622.0 | 3631.2 | 3603.8 | SL1 at 1:50 PM, TP1 at 3:50 PM, then TP2 |
| 28 Dec 7:00 AM BUY | 3621.2 | 3612.1 | 3602.9 | 3630.4 | SL1 at 7:15 AM, past SL2 at 8:00 AM |
| 29 Dec 12:45 AM SELL | 3593.0 | 3602.4 | 3611.8 | 3583.6 | SL1 at 4:55 AM, past SL2 at 6:30 AM |
| 29 Dec 2:45 PM BUY | 3613.0 | 3604.0 | 3594.9 | 3622.0 | SL1 at 3:50 PM, past SL2 at 4:00 PM |

## Our levels against LuxAlgo's on Uday's chart

D = 2.5 x ATR(200) at the signal candle. For the same candle our distance to SL1 differs from LuxAlgo's by $0.00 at the median and at most $0.05 on 5m (443 signals) and $0.09 on 15m
(483 signals). Typical D is $12 on 5m and $20 on 15m. The signals differ more: ours comes on the same candle for 197 of 443 (5m) and 219 of 483 (15m), and within two candles for 279 and
324. When the candle differs, so do all four levels.
