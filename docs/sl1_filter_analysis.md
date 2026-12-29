# Where the ADX and DI filter misses profit

**Uday chose level 25 for the demo on 29 Dec 2026.** "Now" below means level 22, used until then.

Uday asked (29 Dec 2026) for a looser filter and first an analysis. This explores data already used for tests, so nothing here is proven. 14 more tries (levels and the rising rule).
Run: `python -m goldbot.filter_analysis`. Plain SL1 rule, 15m, out at TP2, BrightFunded costs, 0.25% risk, 2009-2026: 4,284 trades, 1,130 won, PF 0.86.
ADX and DI are those of the last candle finished before SL1 was touched. The present filter skips a trade when ADX is 22 or more and the DI lines are against it.

**The DI lines are against the trade in 97% of all SL1 touches** (4,170 of 4,284), because price has just moved 2.5 ATR against the signal. So the filter is in practice an ADX limit.

## What the present filter skips: 2,860 trades, 731 won

The skipped winners would have brought 441.7%, the skipped losers would have cost 536.6%: together -94.9%.

| ADX at SL1, DI against | Trades | Won | Total | PF 2009-2018 | PF 2019-2026 |
|---|---|---|---|---|---|
| 0-15 (traded now) | 423 | 29% | -0.6% | 0.98 | 1.01 |
| 15-18 (traded now) | 331 | 27% | -5.2% | 0.98 | 0.82 |
| 18-22 (traded now) | 556 | 26% | -14.1% | 0.81 | 0.94 |
| 22-25 | 413 | 25% | -14.6% | 0.67 | 1.00 |
| 25-30 | 633 | 26% | -18.9% | 0.80 | 0.89 |
| 30-35 | 469 | 25% | -18.0% | 0.83 | 0.76 |
| 35-40 | 361 | 25% | -12.5% | 0.78 | 0.86 |
| 40-50 | 550 | 27% | -13.4% | 0.89 | 0.84 |
| 50 and more | 434 | 25% | -17.5% | 0.69 | 0.93 |

| Skipped trades by | Group | Trades | Won | Total | PF 2009-2018 | PF 2019-2026 |
|---|---|---|---|---|---|---|
| ADX over 3 candles | falling | 894 | 27% | -17.1% | 0.84 | 0.97 |
| | rising | 1,966 | 25% | -77.9% | 0.76 | 0.83 |
| Gap between the DI lines | 0-5 | 91 | 19% | -8.5% | 0.67 | 0.34 |
| | 5-10 | 222 | 25% | -8.7% | 0.58 | 1.06 |
| | 10-15 | 423 | 26% | -10.5% | 0.93 | 0.79 |
| | 15-20 | 603 | 26% | -18.2% | 0.86 | 0.81 |
| | 20-30 | 1,048 | 26% | -31.8% | 0.78 | 0.91 |
| | over 30 | 473 | 25% | -17.3% | 0.69 | 0.99 |

- No skipped group made money in both periods. The nearest is ADX 30-35 and falling: 175 trades, +0.3%, PF 0.99 and 1.04. One such group out of twelve is what luck gives.
- Falling ADX is the better side in both periods, but still loses.
- Trades with the DI lines on their side (114 in 17 years) had PF 1.25 and 1.09. The filter already takes them all.

## Looser levels

| Skip when DI is against and ADX is at least | Trades a week | Won | PF all | Total 2009-2018 | Total 2019-2026 | PF 2024-2026 |
|---|---|---|---|---|---|---|
| 18 | 1.4 | 29% | 0.97 | -3.4% | -3.9% | 1.01 |
| 20 | 1.8 | 29% | 0.96 | +4.3% | -16.3% | 0.90 |
| **22 (now)** | **2.1** | **28%** | **0.93** | **-7.9%** | **-15.1%** | **0.97** |
| 25 | 2.6 | 28% | 0.93 | -28.8% | -1.7% | 1.12 |
| 28 | 3.0 | 27% | 0.91 | -34.4% | -10.4% | 1.03 |
| 30 | 3.2 | 27% | 0.91 | -37.8% | -10.6% | 0.99 |
| 35 | 3.7 | 27% | 0.89 | -49.4% | -14.4% | 0.93 |
| 40 | 4.0 | 27% | 0.90 | -48.6% | -20.0% | 0.89 |
| no filter | 4.8 | 26% | 0.86 | -75.4% | -35.8% | 0.89 |
| 22, only while ADX is rising | 3.2 | 28% | 0.91 | -28.7% | -17.0% | 0.92 |

Every step looser adds trades and loses more over the whole time. 25 is the mildest step: about one more trade every two weeks, the best result since 2019, but worse before 2019.
Groups come from the plain rule's trades. With a filter some later signals are free to trade, so the totals do not add up exactly.
