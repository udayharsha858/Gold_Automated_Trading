# Results: trend and momentum before a trade opens

Plan: `docs/entry_momentum_test_plan.md`, committed before the run. Code: `goldbot/entry_momentum.py`. Base v1.50 (trades against the trend at half risk), both bots with one trade at a time, 0.5% risk without
compounding, BrightFunded costs, data to 13 November 2026.

**No version meets the plan's conditions, so v1.50 stays.** "Momentum" (no entry while RSI is strongly against the trade) did well since 2022 but worse in 2009-2021. It is worth watching on the demo trades.

## Both bots together

| Version | 2022-2026: trades | Deepest fall | Worst month | Losses in a row | PF | Total | 2009-2021: fall | Worst month | In a row | Total |
|---|---|---|---|---|---|---|---|---|---|---|
| **v1.50 now** | 902 | 10.6% | -3.6% | 15 | 1.11 | +24.5% | 13.8% | -3.8% | 16 | +8.4% |
| momentum: no entry while RSI is strongly against | 769 | 11.4% | -3.3% | 14 | 1.17 | +31.7% | 20.4% | -4.0% | 15 | -0.8% |
| both: momentum and a strong trend | 720 | 8.3% | -3.9% | 14 | 1.08 | +13.5% | 15.4% | -4.2% | 18 | +0.9% |
| wait: enter after momentum has turned | 843 | 23.6% | -5.0% | 10 | 0.92 | -15.3% | 8.9% | -2.3% | 9 | +5.0% |

| Version | 2026: fall | In a row | Total | Accounts of 201: failed | Passed | Started 2022-2026 (48): failed | Passed |
|---|---|---|---|---|---|---|---|
| **v1.50 now** | 7.9% | 8 | +14.6% | 7 | 37 | 6 | 17 |
| momentum | 8.0% | 7 | +17.8% | 1 | 28 | 0 | 17 |
| both | 6.8% | 7 | +4.7% | 4 | 12 | 0 | 10 |
| wait | 8.0% | 7 | -3.5% | 13 | 0 | 13 | 0 |

Accounts are followed for a year against the firm's 4% daily and 8% total limits, and overlap, so they are not independent.

## Each bot alone, 2022-2026 (fall, total)

| Version | 15m SL1 | 5m Dip |
|---|---|---|
| v1.50 now | 8.3%, +11.9% | 16.2%, +12.5% |
| momentum | 6.6%, +13.2% | 10.9%, +15.4% |
| both | 7.8%, +14.5% | 7.6%, -0.7% |
| wait | 18.8%, -11.1% | 13.2%, +8.9% |

## Does the check leave out the worse trades?

Average result of today's trades at full size, in R:

| Bot, check | 2009-2021: left out / kept | 2022-2026: left out / kept | t, all years |
|---|---|---|---|
| 15m, momentum | +0.09 (68) / -0.03 | -0.19 (115) / +0.13 | 1.1 |
| 15m, both | -0.19 (26) / +0.01 | -0.35 (22) / +0.07 | 1.4 |
| 5m, momentum | -0.13 (11) / +0.03 | +0.01 (76) / +0.05 | 0.4 |
| 5m, both | +0.25 (44) / -0.32 | +0.12 (248) / -0.02 | -1.7 |

- **15m, momentum:** good since 2022 (t 1.9), the other way round before. So it may be luck.
- **15m, both:** the right direction in both periods, but only 48 trades in 17 years.
- **5m, strong trend only:** leaves out the better trades. A trend with ADX of 22 or more was not a better time to enter.
- **Wait:** the entry comes later, at a worse price. On the 15m bot 41% of the trades win instead of 29%, but the average win falls from 1.92 R to 0.91 R.

## Looked at afterwards

"Momentum" on the 5m bot only, with the 15m bot unchanged: 2022-2026 fall 10.6%, total +24.1%, 4 failed accounts. Practically the same as now.

## How far to trust this

These were tries of about number 400 to 407 on the same prices. A gain in one period with t under 2 is what luck gives after that many. The demo trades are new data: their RSI at the entry can be read from the chart afterwards, so
"momentum" can be judged on them without changing the bots.
