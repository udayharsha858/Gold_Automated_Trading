# Results: the LuxAlgo layout as entries, 3 to 5 trades a day

Plan: [luxalgo_layout_test_plan.md](luxalgo_layout_test_plan.md), committed before the run. **0 of 48 combinations passed**, 223 tries in all.
Run: `python -m goldbot.luxlayout results.csv`. PF is profit factor (above 1 makes money). R is one stop distance.

## 1. LuxAlgo's own signals on Uday's layout

Read from TradingView's table view. All signals are counted, also those the classifier setting hides on the chart. Entry at the next candle's
open, stop at LuxAlgo's SL1, $0.48 an ounce for costs.

| | 5m, 2 Nov to 29 Dec 2026 | 15m, 1 Jul to 29 Dec 2026 |
|---|---|---|
| Signals a day | 11.6 | 4.1 |
| Exit at TP1 | 367 trades, 44% won, PF 0.72 | 409 trades, 48% won, PF 0.90 |
| Exit at the exit cross | 268 trades, 43% won, PF 0.93 | 301 trades, 46% won, PF 0.98 |
| Exit at the opposite signal | 413 trades, 44% won, PF 0.80 | 448 trades, 46% won, PF 0.96 |

- **Before a signal** price has pushed about 2 ATR one way within 3 to 6 candles. The contrarian signal is against that push.
- **After a signal** the average move over 3 to 48 candles is not distinguishable from zero (all t between -1.3 and 1.8).
- Turns of Smart Trail, Trend Catcher, Trend Tracer and Neo Cloud, and the exit crosses, show no direction afterwards either (all t between -1.7 and 0.7).
- The exit cross only appears after a trade has gone the right way by about 1.3 to 2.6 ATR, so the crosses on the chart look better than trading the signals.
- Structure labels and order blocks are drawings, not values in the table, so they were not measured this way.

## 2. Our versions, BrightFunded costs, 5m

| Entry and exit | Trades a day | Won, 2024-2026 | PF 2009-2018 | PF 2019-2026 | PF 2024-2026 | PF 2026 |
|---|---|---|---|---|---|---|
| `lux`, movement exit | 3.6 | 50% | 0.66 | 0.80 | 0.92 | 0.92 |
| `lux`, fixed 1.5 R target | 3.8 | 42% | 0.71 | 0.83 | 0.94 | 1.01 |
| `all`, movement exit | 2.3 | 49% | 0.73 | 0.82 | 0.96 | 1.09 |
| `all`, fixed target | 2.8 | 42% | 0.72 | 0.82 | 0.93 | 0.95 |
| `dip`, movement exit | 1.4 | 52% | 0.67 | 0.85 | 1.05 | 1.22 |
| `dip`, fixed target | 1.3 | 43% | 0.72 | 0.85 | 1.00 | 1.12 |

- More trades a day means a lower PF. Every entry on 5m makes a little before costs (PF 1.02 to 1.37 over all years) and loses it to the spread.
- The movement exit wins more often than the fixed target. For `dip` and `all` it also earned more in 2024-2026, for `lux` slightly less.
- By the measure in the plan, `turn` and `push` with the tracer exit are best (0.933 on 5m and 0.930 on 15m) but trade 0.3 and 0.7 times a day.
- `dip` with the movement exit is the closest to what Uday asked for. **That is a choice made after seeing the results**, its 2024-2026 t is 0.6, and it
  loses over the whole period.

## 3. Risk and the daily target

One-phase accounts, one started each month: +8% first, or -8% in all / -4% in a day first. Limits from review sites, unconfirmed. The day ends at +3%,
and no trade is opened that could take it past -4%. Accounts overlap, so they are not independent, and open ones are left out.

| Entry (movement exit, 5m) | Risk | Days at +2% | Days at +3% | Days at -2% | Reached +8%, 2024-2026 | Reached +8%, 2009-2026 |
|---|---|---|---|---|---|---|
| `dip` | 0.25% | 0.5% | 0.0% | 0.0% | 12 of 13 | 13 of 185 |
| `dip` | 0.5% | 3.1% | 1.5% | 0.0% | 13 of 25 | 19 of 198 |
| `dip` | 1% | 9.2% | 6.1% | 4.2% | 11 of 31 | 15 of 204 |
| `dip` | 2% | 14.6% | 10.6% | 21.4% | 8 of 35 | 9 of 208 |
| `lux` | 0.25% | 1.1% | 0.1% | 0.0% | 12 of 32 | 12 of 205 |
| `lux` | 0.5% | 5.7% | 3.1% | 3.1% | 11 of 33 | 18 of 206 |
| `lux` | 1% | 16.2% | 9.6% | 24.0% | 9 of 35 | 16 of 208 |
| `lux` | 2% | 21.7% | 18.9% | 35.8% | 4 of 35 | 9 of 208 |

Days are for 2024-2026. With `dip` at 0.25% an account that got to +8% took 131 trading days in the middle case, at 0.5% 51.

2% a day from four trades at 0.5% risk needs +1 R from the average trade. The best 5m rule with more than one trade a day averaged +0.03 R in 2024-2026.
