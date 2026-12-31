# Results: tick volume at the signal

Plan: `docs/volume_test_plan.md`, committed before the run. Code: `goldbot/volume.py`. Demo rules as in v1.30, 8% cost limit, BrightFunded costs, 0.5% risk without compounding.
Data: quotes per minute counted from HistData's tick files, March 2009 to 13 November 2026, no gaps against the price data. RV is the candle's quotes over the average at the same clock time on
the 20 trading days before.

**No filter is good enough to add.** "Skip high" on the 5m Trend bot looks better, but the evidence is weak. The demo bots stay unchanged.

| Bot | Version | Trades 2009-26 | PF 2009-18 | PF 2019-26 | PF 2022-26 | PF 2026 | Total 2022-26 | t, removed against kept |
|---|---|---|---|---|---|---|---|---|
| Trend 5m | now | 604 | 1.11 | 1.09 | 1.11 | 1.22 | +12.5% | |
| Trend 5m | skip high (RV over 1.5) | 445 | 2.33 (24 trades) | 1.19 | 1.19 | 1.33 | +17.1% | 1.8 |
| Trend 5m | only high | 187 | 0.64 | 0.83 | 0.86 | 0.87 | -4.6% | -1.8 |
| Trend 5m | skip low (RV under 1.0) | 454 | 0.73 | 1.05 | 1.06 | 1.30 | +5.7% | -1.4 |
| SL1 15m | now | 858 | 0.95 | 1.07 | 1.08 | 1.11 | +13.5% | |
| SL1 15m | skip high | 658 | 0.85 | 1.10 | 1.12 | 1.01 | +16.1% | 1.0 |
| SL1 15m | only high | 370 | 0.78 | 1.00 | 1.04 | 1.49 | +2.9% | -1.0 |
| SL1 15m | skip low | 733 | 0.96 | 1.08 | 1.07 | 1.30 | +10.9% | 0.7 |
| SL1 15m, at the touch | skip high | 671 | 0.79 | 1.14 | 1.14 | 1.37 | +18.8% | 0.3 |
| SL1 15m, at the touch | only high | 246 | 1.30 | 0.87 | 0.88 | 0.69 | -5.9% | -0.3 |
| SL1 15m, at the touch | skip low | 624 | 1.11 | 1.02 | 1.06 | 1.13 | +7.3% | 0.1 |

Both bots on one account, one trade at a time:

| Version | Trades 2022-26 | PF 2009-18 | PF 2019-26 | PF 2022-26 | Total 2022-26 | Deepest fall 2022-26 | PF 2026 | Total 2026 |
|---|---|---|---|---|---|---|---|---|
| now | 902 | 1.03 | 1.09 | 1.09 | +24.6% | 16.5% | 1.19 | +15.9% |
| skip high in both | 706 | 0.93 | 1.15 | 1.16 | +33.0% | 10.8% | 1.14 | +9.9% |
| only high in both | 328 | 0.82 | 0.95 | 0.97 | -2.5% | 19.7% | 1.19 | +5.3% |
| skip low in both | 733 | 0.98 | 1.06 | 1.05 | +11.4% | 22.2% | 1.30 | +17.6% |
| skip high in Trend only (looked at afterwards) | 800 | 1.02 | 1.11 | 1.12 | +28.8% | 15.8% | 1.22 | +16.4% |

## Why "skip high" on Trend is not enough

- It meets the plan's first condition (better in both periods, and the removed trades are worse). But t is 1.8, the best of 9 new tries and about 371 in all on these prices. The plan asked for about 3.
- 2009-2018 rests on 24 trades.
- **On more trades the effect is gone.** Without the 8% cost limit there are 6,846 Trend trades. There the signals with high volume did as well as the others (-0.12 R against -0.14 R, t -0.5; before costs +0.04 R against +0.04 R).
- Added to Trend only, the account changes little: PF 1.09 to 1.12 in 2022-2026.

SL1 "skip low" also meets the first condition, but by 0.01 in each period (t 0.7), and it earns less.

## The volume itself

- **Is tick volume real information?** Partly. Against COMEX gold futures volume (Yahoo, 12,283 hours, August 2024 to November 2026) the rank correlation is 0.71, and 0.64 for relative volume. When ticks were high (RV
  over 1.5), futures volume was high too in 60% of the hours, against 9% otherwise. So the data is usable; it just does not separate good signals from bad ones here.
- **Brokers differ.** This is HistData's feed. JustMarkets' and BrightFunded's own counts were not available, so the same limit could pick different candles there. Dukascopy refused the download (429).

For information: limits of 1.25 and 2.0 for "skip high" give Trend PF 1.25 and 1.16 over 2009-2026 (now 1.09), and SL1 0.91 and 1.01 (now 1.04).

## Next

MT5 keeps the broker's tick volume in its own candle history, so the demo trades can be checked for this afterwards without changing the bots. That is new data, and a clean test of "skip high".
