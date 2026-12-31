# Results: stop below the previous low

Plan: `docs/low_stop_test_plan.md`, committed before the run. Code: `goldbot/low_stop.py`. Trend rule on 5m, BrightFunded costs, 0.25% risk with the lot sized to the stop, trades whose
cost is over 8% of the stop skipped. Data to 13 November 2026, so the trade that raised the idea (31 December) is not in it.

**No version passes.** The present stop (2.5 x ATR 200) stays.

| Version | Trades 2009-26 | Wins | Middle stop | PF 2009-26 | Total | PF 2009-18 | PF 2019-26 | PF 2022-26 |
|---|---|---|---|---|---|---|---|---|
| now | 604 | 55% | $10.83 | 1.10 | +6.4% | 1.11 | 1.09 | 1.11 |
| candle (signal candle's low) | 62 | 37% | $7.77 | 1.31 | +3.0% | 1 trade | 1.35 | 1.38 |
| swing (last swing low) | 1089 | 66% | $9.45 | 1.07 | +5.7% | 0.85 | 1.13 | 1.14 |
| further (swing low or present stop, the further one) | 1232 | 64% | $9.81 | 0.99 | -1.3% | 0.96 | 0.99 | 0.99 |

- **Candle** is usually closer than $6, so the cost limit leaves only 62 trades in 17 years. Too few to judge.
- **Swing** is better in 2019-2026 and worse in 2009-2018. On the 408 signals both versions took: +5.4% now, +5.0% with the swing low.
- **Further** is the closest to Uday's trade. It takes more trades because the wider stop gets more signals under the cost limit, and those extra trades lose.

## What happens to the same trades with the further stop

582 signals were traded by both. In 360 of them the swing low was further away (middle stop $14.23 against $11.12):

| | Trades | Effect on the total |
|---|---|---|
| Losing stops avoided | 27 of 150, and 21 of them then won | +8.1% |
| Winners, now with a smaller lot | 209, average win 0.90 R down to 0.68 R | -11.7% |
| All 360 | +9.7% now, +6.1% with the further stop | -3.6% |

So the idea does save trades like that one, about one losing stop in six, but the smaller lot takes more from the winners than the saved trades give back.

## How far to trust this

- Every t is about 1 or less, for the present rule too (0.8). The difference per trade has t -1.4 for `further` and -0.1 for `swing`: no proof that they are worse, but no sign that they help.
- These were tries 360 to 362 on the same prices, so a slightly better number in one period would not have been evidence.
- Swing lows of 3 and 8 candles each side (information only) give the same picture: `swing` 1.06 and 1.03, `further` 1.00 and 0.98 over 2009-2026.
