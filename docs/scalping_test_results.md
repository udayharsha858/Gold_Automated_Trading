# Scalping test results

Plan: [scalping_test_plan.md](scalping_test_plan.md), fixed before the run. **None of the 18 combinations passed.**

Without costs a few ideas show a small edge, but spread and slippage (about $0.50 an ounce per trade) are larger than it.
The closest, `ny_range` on 30m, roughly broke even in 2019-2026 after losing 38% in 2009-2018, so it was not chosen.
This rules out these 18 rule sets at these costs, not every possible scalping method.

## Choose 2009-2018

| Idea | Chart | Trades | Profit factor, no costs | Normal costs | Double costs | t, normal | Return, normal |
|---|---|---|---|---|---|---|---|
| `asia_fade` | 5m | 12808 | 1.03 | 0.45 | 0.20 | -41.0 | -100.0% |
| `asia_fade` | 15m | 4057 | 1.05 | 0.64 | 0.39 | -12.9 | -96.6% |
| `asia_fade` | 30m | 1710 | 0.98 | 0.63 | 0.41 | -8.2 | -67.7% |
| `day_level_sweep` | 5m | 1677 | 1.05 | 0.64 | 0.42 | -9.0 | -85.8% |
| `day_level_sweep` | 15m | 1592 | 1.05 | 0.72 | 0.52 | -6.3 | -74.4% |
| `day_level_sweep` | 30m | 1530 | 1.03 | 0.74 | 0.55 | -5.4 | -68.0% |
| `momentum` | 5m | 6820 | 1.01 | 0.63 | 0.42 | -19.1 | -100.0% |
| `momentum` | 15m | 3145 | 1.07 | 0.77 | 0.58 | -7.0 | -89.9% |
| `momentum` | 30m | 2138 | 1.12 | 0.86 | 0.68 | -3.4 | -60.5% |
| `ny_range` | 5m | 1040 | 0.95 | 0.75 | 0.61 | -3.9 | -42.8% |
| `ny_range` | 15m | 1006 | 1.00 | 0.79 | 0.64 | -3.1 | -34.7% |
| `ny_range` | 30m | 988 | 0.95 | 0.75 | 0.61 | -3.6 | -38.0% |
| `spike_fade` | 5m | 3649 | 0.99 | 0.54 | 0.30 | -17.3 | -98.2% |
| `spike_fade` | 15m | 1744 | 0.91 | 0.63 | 0.44 | -9.3 | -80.1% |
| `spike_fade` | 30m | 1424 | 0.93 | 0.70 | 0.53 | -6.5 | -64.6% |
| `trend_pullback` | 5m | 17771 | 1.09 | 0.58 | 0.29 | -32.2 | -100.0% |
| `trend_pullback` | 15m | 6186 | 1.09 | 0.73 | 0.49 | -11.1 | -95.2% |
| `trend_pullback` | 30m | 3258 | 1.13 | 0.83 | 0.60 | -4.9 | -62.1% |

## Check 2019-2026

| Idea | Chart | Trades | Profit factor, no costs | Normal costs | Double costs | t, normal | Return, normal |
|---|---|---|---|---|---|---|---|
| `asia_fade` | 5m | 10974 | 0.98 | 0.60 | 0.40 | -24.5 | -100.0% |
| `asia_fade` | 15m | 3763 | 1.00 | 0.75 | 0.57 | -8.1 | -89.4% |
| `asia_fade` | 30m | 1637 | 0.99 | 0.79 | 0.63 | -4.2 | -48.0% |
| `day_level_sweep` | 5m | 1443 | 1.01 | 0.72 | 0.56 | -5.9 | -72.7% |
| `day_level_sweep` | 15m | 1355 | 1.08 | 0.85 | 0.69 | -2.8 | -46.4% |
| `day_level_sweep` | 30m | 1270 | 1.04 | 0.84 | 0.70 | -2.8 | -43.6% |
| `momentum` | 5m | 5312 | 0.96 | 0.73 | 0.58 | -11.0 | -99.2% |
| `momentum` | 15m | 2428 | 1.05 | 0.87 | 0.73 | -3.3 | -64.7% |
| `momentum` | 30m | 1570 | 1.09 | 0.92 | 0.80 | -1.4 | -30.7% |
| `ny_range` | 5m | 856 | 1.13 | 0.99 | 0.87 | -0.1 | -2.7% |
| `ny_range` | 15m | 823 | 1.15 | 1.01 | 0.89 | 0.1 | 0.4% |
| `ny_range` | 30m | 774 | 1.21 | 1.05 | 0.92 | 0.6 | 6.4% |
| `spike_fade` | 5m | 1922 | 1.06 | 0.74 | 0.53 | -6.4 | -69.8% |
| `spike_fade` | 15m | 1219 | 0.96 | 0.77 | 0.62 | -4.5 | -51.0% |
| `spike_fade` | 30m | 895 | 0.88 | 0.74 | 0.63 | -4.3 | -43.6% |
| `trend_pullback` | 5m | 13776 | 1.04 | 0.72 | 0.50 | -17.9 | -100.0% |
| `trend_pullback` | 15m | 4889 | 1.05 | 0.83 | 0.66 | -6.0 | -78.8% |
| `trend_pullback` | 30m | 2606 | 1.03 | 0.85 | 0.71 | -3.7 | -49.8% |
