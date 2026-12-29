# Results: trend bias, equal highs and lows, CHoCH and trend line break together

Plan: [bias_test_plan.md](bias_test_plan.md), committed before the run. **0 of 24 combinations passed**, 247 tries in all.
Run: `python -m goldbot.bias results.csv`. PF is profit factor (above 1 makes money). BrightFunded costs, stop 2.5 ATR(200).

5m, always on the side where 30m and 1h agree:

| Entry | Trades a day | Exit | Won, 2024-2026 | PF 2009-2018 | PF 2019-2026 | PF 2024-2026 | PF all | PF all, no costs |
|---|---|---|---|---|---|---|---|---|
| `any` one sign | 1.1 | movement | 47% | 0.84 | 0.71 | 0.75 | 0.78 | 1.12 |
| `two` signs | 0.3 | movement | 47% | 0.82 | 0.71 | 0.74 | 0.77 | 1.10 |
| `sequence`: sweep, then CHoCH or line break | 0.1 | movement | 53% | 0.99 | 0.89 | 1.58 | 0.95 | 1.34 |
| `sequence` | 0.1 | Trend Tracer turn | 31% | 1.18 | 1.03 | 1.19 | 1.13 | 1.50 |
| `three` signs | 0.04 | Trend Tracer turn | 32% | 1.12 | 1.00 | 1.10 | 1.07 | 1.39 |
| `random` | 2.4 | movement | 49% | 0.73 | 0.79 | 0.84 | 0.76 | 1.08 |

- **15m:** no entry is above 1 in both periods. `any` with the movement exit is closest (1.00 and 0.86, 0.4 trades a day).
- **3 to 5 trades a day is not there.** Within 03:00-12:00 New York with the trend, one sign appears about once a day, two agree about every third day, and all three about once in 25 days.
- One or two signs are no better than random entries in the same direction. In 2019-2026 they are below 1 even before costs with the movement exit.
- **Best: `sequence` on 5m with the Trend Tracer exit.** 432 trades in 17 years, above 1 in both periods, but t is 0.8 (3.4 needed), it wins only 29% of
  the time and trades about once in 10 days. The movement exit's 1.58 for 2024-2026 comes from 62 trades and is 0.89 to 0.99 in the longer periods.
- 2% days: 1.9% of days for `any` at 0.5% risk in 2024-2026, and none of its 34 test accounts reached +8% before the loss limit.

**What this proves.** After 247 tries on the same prices, a good number here would mean little, because luck alone produces some. A bad number still counts: these
rules lost on prices they were not tuned to. Only trades on new prices can confirm a rule.
