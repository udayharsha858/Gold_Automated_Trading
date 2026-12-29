# What LuxAlgo's tools do, and what works on gold

Plan: [luxalgo_test_plan.md](luxalgo_test_plan.md), committed before the run. **0 of 21 combinations passed.** The most useful finding is a
simpler 4h rule, `trail_strong`, which did better than our present 4h trend rules but is not proven.

LuxAlgo's paid code is closed. These are our own rules built from public pages, pictures and videos, so the results do not
measure the paid product.

## What was studied

- Product pages for [Signals & Overlays](https://www.luxalgo.com/library/indicator/luxalgo-signals-overlays/) and
  [Price Action Concepts](https://www.luxalgo.com/library/indicator/luxalgo-price-action-concepts/), and the main picture of each.
- Full transcripts of three LuxAlgo videos: [Signals & Overlays v6](https://www.youtube.com/watch?v=wIJgI1905aA) (plus three still frames),
  [Price Action Concepts](https://www.youtube.com/watch?v=rD776uLM4P0), [5-minute scalping](https://www.youtube.com/watch?v=jlzkhwtIghk).
  The videos were read, not watched from start to end.

## Feature by feature

| LuxAlgo feature | What is public | Our reading (guess where marked) | On gold |
|---|---|---|---|
| Confirmation signals | Trend following, "sensitivity" 12 by default, formula not given | Guess: a flip of an ATR trailing stop | Weak alone on 4h, loses on 15m |
| Strong (+) signals | Agree with the larger trend | Same flip plus a trend filter | Best of the seven, not proven |
| Smart Trail | A trailing stop that also acts as support or resistance | Guess: ATR trailing stop with a band | Useful as an exit, poor as a retest entry |
| Reversal Zones | Areas for tops, bottoms and taking profit | Guess: an average plus and minus some ATRs | Loses as an entry |
| Exit crosses, ML grade 1-4, Autopilot | Named, not explained | Cannot be rebuilt honestly | Not tested |
| Candle colours | Green up, red down, purple unclear | Trend and trail agree or disagree | Display idea, not tested as a trade |
| CHoCH and BOS | Close through the last swing, 5 and 50 candles | Public definition | About break-even on 1h, small gain on 4h |
| Order blocks | Zone at the start of the move that broke structure | Public definition, without the volume part | Loses on every chart |
| Fair value gaps | Three-candle gap | Public definition, newest gap only | Loses on 15m and 1h, small gain on 4h |
| Liquidity grabs, equal highs and lows | Wick through a liquid level | Our earlier `sweep` tests are close to this | Did not pass earlier |
| Fibonacci, previous day levels | Standard levels | Our earlier `fibonacci` and `day_level_sweep` tests | Did not pass earlier |

**Repainting.** The v6 video says nothing repaints once a candle has closed. We could not check that without the paid tool. A signal can
still come and go before the close, and swing labels appear late because a swing is only known some candles afterwards. Pictures of past charts hide that delay.
In our version every signal was checked to stay the same when later candles arrive.

**Claims.** LuxAlgo itself says in the v6 video that following any indicator blindly loses money. No independent test of the paid signals with
costs was found. [A separate gold test](https://fxabsolute.com/research/xauusd-strategy-backtest) of order blocks, fair value gaps and structure breaks on
15m also found every one losing after costs.

**Licence.** LuxAlgo's free Smart Money Concepts script is marked CC BY-NC-SA 4.0 in
[a public copy](https://gist.github.com/deeppanara/93863bafe965047b9ac36cb01e7c397f): non-commercial, and changed versions must carry the same licence. None of its code is used here.

## A closer look at `trail_strong`, done after seeing the results

Rule: 4h candle closes across a 3 ATR trailing stop, in the direction of the 200-candle EMA; exit when a candle closes back across it.

| 4h rules, 2009-2026 | Trades | PF | PF, double costs | t | Return | Max drawdown |
|---|---|---|---|---|---|---|
| `trail_strong` | 394 | 1.41 | 1.21 | 2.3 | +29.9% | 5.9% |
| Present trend rules | 819 | 1.17 | 1.01 | 1.6 | +28.4% | 9.7% |

- It was ahead in both periods: PF 1.46 against 1.15 in 2009-2018, and 1.36 against 1.19 in 2019-2026.
- **Most of this is not the entry.** Twenty sets of random entries in the trend direction with the same exit had a middle PF of 1.24, and 1 in 20 reached
  about 1.39. The trend filter and the trailing exit do most of the work.
- Since 2019 only the buys made money (PF 1.96); the sells lost (0.66). Gold rose strongly in those years.
- t of 2.3 is below the 3.3 needed after 111 tries, and all these years have been used before. Only new demo data can confirm it.
- The two rules are scored alike here, but it holds a wider emergency stop (4 ATR), so real position sizes would differ.

Run: `python -m goldbot.luxstyle results.csv` and `python -m goldbot.luxcheck`. PF is profit factor. `random` is a control, not a candidate.

## Choose 2009-2018

| Idea | Chart | Trades | Win rate | PF, no costs | PF | PF, double costs | t | Return | Max drawdown |
|---|---|---|---|---|---|---|---|---|---|
| `trail_flip` | 15m | 6470 | 31.1% | 1.02 | 0.80 | 0.63 | -6.2 | -94.9% | 94.9% |
| `trail_strong` | 15m | 3506 | 31.5% | 1.11 | 0.87 | 0.69 | -2.9 | -66.9% | 67.2% |
| `trail_retest` | 15m | 11440 | 28.5% | 0.99 | 0.56 | 0.35 | -22.1 | -98.7% | 98.7% |
| `structure` | 15m | 2989 | 30.6% | 1.07 | 0.85 | 0.68 | -2.7 | -69.8% | 70.3% |
| `order_block` | 15m | 2716 | 34.6% | 1.06 | 0.74 | 0.56 | -7.5 | -90.5% | 90.6% |
| `fvg` | 15m | 4853 | 33.6% | 1.01 | 0.68 | 0.49 | -13.3 | -99.5% | 99.5% |
| `reversal_zone` | 15m | 6301 | 50.9% | 0.98 | 0.68 | 0.47 | -14.3 | -99.1% | 99.1% |
| `random` | 15m | 3006 | 31.1% | 1.16 | 0.88 | 0.68 | -2.4 | -51.0% | 51.1% |
| `trail_flip` | 1h | 1530 | 35.1% | 1.18 | 1.01 | 0.87 | 0.1 | +0.3% | 21.8% |
| `trail_strong` | 1h | 820 | 35.9% | 1.37 | 1.17 | 1.01 | 1.3 | +30.4% | 10.2% |
| `trail_retest` | 1h | 3118 | 29.6% | 0.95 | 0.69 | 0.52 | -6.8 | -49.8% | 51.5% |
| `structure` | 1h | 751 | 36.9% | 1.13 | 0.97 | 0.83 | -0.3 | -6.4% | 19.6% |
| `order_block` | 1h | 668 | 32.3% | 0.96 | 0.81 | 0.69 | -2.7 | -37.1% | 38.8% |
| `fvg` | 1h | 1196 | 35.3% | 1.09 | 0.89 | 0.74 | -2.0 | -37.8% | 41.2% |
| `reversal_zone` | 1h | 1631 | 50.9% | 0.93 | 0.77 | 0.64 | -4.9 | -58.4% | 58.8% |
| `random` | 1h | 769 | 32.0% | 1.24 | 1.05 | 0.90 | 0.4 | +5.6% | 10.2% |
| `trail_flip` | 4h | 386 | 38.6% | 1.32 | 1.12 | 0.95 | 0.8 | +8.2% | 5.0% |
| `trail_strong` | 4h | 208 | 41.8% | 1.71 | 1.46 | 1.24 | 1.8 | +16.8% | 2.7% |
| `trail_retest` | 4h | 672 | 33.3% | 1.10 | 0.94 | 0.81 | -0.5 | -2.8% | 5.7% |
| `structure` | 4h | 178 | 33.1% | 1.28 | 1.10 | 0.94 | 0.4 | +3.5% | 4.5% |
| `order_block` | 4h | 214 | 30.8% | 0.89 | 0.79 | 0.70 | -1.7 | -15.3% | 17.1% |
| `fvg` | 4h | 341 | 39.3% | 1.30 | 1.13 | 1.00 | 1.1 | +14.3% | 10.9% |
| `reversal_zone` | 4h | 412 | 52.4% | 1.00 | 0.89 | 0.79 | -1.1 | -10.1% | 13.4% |
| `random` | 4h | 194 | 38.1% | 1.66 | 1.41 | 1.20 | 1.6 | +13.2% | 3.4% |

## Check 2019-2026

| Idea | Chart | Trades | Win rate | PF, no costs | PF | PF, double costs | t | Return | Max drawdown |
|---|---|---|---|---|---|---|---|---|---|
| `trail_flip` | 15m | 5324 | 33.1% | 1.06 | 0.89 | 0.76 | -2.8 | -71.5% | 79.6% |
| `trail_strong` | 15m | 2903 | 33.8% | 1.14 | 0.97 | 0.83 | -0.6 | -22.5% | 54.4% |
| `trail_retest` | 15m | 8875 | 30.9% | 0.99 | 0.70 | 0.52 | -11.9 | -88.8% | 88.9% |
| `structure` | 15m | 2443 | 32.0% | 1.04 | 0.89 | 0.76 | -2.1 | -50.6% | 58.9% |
| `order_block` | 15m | 2207 | 30.4% | 0.87 | 0.70 | 0.58 | -8.1 | -90.7% | 91.0% |
| `fvg` | 15m | 3667 | 33.6% | 1.01 | 0.78 | 0.63 | -7.4 | -94.2% | 94.2% |
| `reversal_zone` | 15m | 5133 | 50.1% | 0.94 | 0.75 | 0.60 | -9.7 | -95.2% | 95.3% |
| `random` | 15m | 2531 | 30.8% | 1.08 | 0.90 | 0.76 | -1.8 | -39.0% | 50.4% |
| `trail_flip` | 1h | 1258 | 35.9% | 1.16 | 1.03 | 0.91 | 0.4 | +5.6% | 13.3% |
| `trail_strong` | 1h | 677 | 34.1% | 1.30 | 1.15 | 1.02 | 1.2 | +20.4% | 9.1% |
| `trail_retest` | 1h | 2327 | 31.1% | 1.03 | 0.85 | 0.71 | -2.6 | -21.8% | 22.6% |
| `structure` | 1h | 583 | 32.9% | 1.13 | 1.00 | 0.88 | -0.0 | -1.9% | 15.2% |
| `order_block` | 1h | 542 | 32.8% | 0.98 | 0.86 | 0.77 | -1.7 | -23.7% | 29.7% |
| `fvg` | 1h | 944 | 36.4% | 1.14 | 0.99 | 0.88 | -0.1 | -4.0% | 21.0% |
| `reversal_zone` | 1h | 1299 | 50.6% | 0.91 | 0.81 | 0.72 | -3.5 | -44.9% | 50.4% |
| `random` | 1h | 609 | 35.6% | 1.40 | 1.23 | 1.09 | 1.6 | +25.8% | 5.1% |
| `trail_flip` | 4h | 346 | 39.0% | 1.30 | 1.12 | 0.97 | 0.7 | +7.1% | 7.5% |
| `trail_strong` | 4h | 186 | 43.0% | 1.58 | 1.36 | 1.17 | 1.3 | +11.2% | 5.9% |
| `trail_retest` | 4h | 572 | 35.7% | 0.97 | 0.86 | 0.76 | -1.3 | -5.6% | 6.8% |
| `structure` | 4h | 151 | 38.4% | 1.40 | 1.20 | 1.02 | 0.8 | +6.0% | 5.0% |
| `order_block` | 4h | 154 | 31.2% | 0.91 | 0.82 | 0.74 | -1.2 | -9.9% | 14.5% |
| `fvg` | 4h | 321 | 37.4% | 1.19 | 1.07 | 0.97 | 0.6 | +6.9% | 11.0% |
| `reversal_zone` | 4h | 335 | 53.7% | 1.06 | 0.98 | 0.90 | -0.2 | -2.0% | 13.1% |
| `random` | 4h | 167 | 39.5% | 1.72 | 1.49 | 1.29 | 1.5 | +13.2% | 3.6% |

## 2026 only

| Idea | Chart | Trades | Win rate | PF, no costs | PF | PF, double costs | t | Return | Max drawdown |
|---|---|---|---|---|---|---|---|---|---|
| `trail_flip` | 15m | 594 | 35.5% | 1.13 | 1.07 | 1.02 | 0.6 | +7.5% | 10.0% |
| `trail_strong` | 15m | 310 | 35.2% | 1.38 | 1.31 | 1.25 | 1.5 | +18.5% | 5.5% |
| `trail_retest` | 15m | 1050 | 30.9% | 0.92 | 0.84 | 0.77 | -1.9 | -11.8% | 12.9% |
| `structure` | 15m | 279 | 33.0% | 1.09 | 1.04 | 0.99 | 0.2 | +1.9% | 7.5% |
| `order_block` | 15m | 240 | 32.5% | 0.96 | 0.89 | 0.83 | -0.8 | -9.4% | 11.3% |
| `fvg` | 15m | 398 | 34.2% | 0.99 | 0.92 | 0.85 | -0.8 | -11.7% | 16.2% |
| `reversal_zone` | 15m | 557 | 50.1% | 0.89 | 0.84 | 0.79 | -2.0 | -20.0% | 20.6% |
| `random` | 15m | 281 | 34.9% | 1.15 | 1.08 | 1.02 | 0.5 | +3.7% | 6.5% |
| `trail_flip` | 1h | 135 | 36.3% | 1.13 | 1.08 | 1.02 | 0.3 | +1.7% | 4.7% |
| `trail_strong` | 1h | 73 | 34.2% | 1.25 | 1.20 | 1.14 | 0.5 | +2.7% | 2.9% |
| `trail_retest` | 1h | 258 | 28.7% | 0.94 | 0.89 | 0.85 | -0.6 | -2.0% | 3.4% |
| `structure` | 1h | 67 | 32.8% | 1.14 | 1.09 | 1.04 | 0.2 | +1.1% | 3.5% |
| `order_block` | 1h | 59 | 32.2% | 0.95 | 0.91 | 0.87 | -0.4 | -2.0% | 6.5% |
| `fvg` | 1h | 117 | 39.3% | 1.28 | 1.21 | 1.15 | 1.0 | +7.7% | 5.7% |
| `reversal_zone` | 1h | 136 | 59.6% | 1.29 | 1.24 | 1.20 | 1.2 | +6.4% | 3.0% |
| `random` | 1h | 74 | 29.7% | 1.26 | 1.21 | 1.15 | 0.5 | +2.7% | 3.6% |
| `trail_flip` | 4h | 31 | 48.4% | 2.10 | 1.94 | 1.79 | 1.1 | +3.7% | 1.9% |
| `trail_strong` | 4h | 16 | 56.2% | 3.41 | 3.19 | 2.99 | 1.3 | +3.6% | 1.1% |
| `trail_retest` | 4h | 72 | 38.9% | 1.25 | 1.21 | 1.16 | 0.6 | +1.0% | 1.1% |
| `structure` | 4h | 15 | 46.7% | 0.92 | 0.86 | 0.80 | -0.2 | -0.5% | 1.7% |
| `order_block` | 4h | 21 | 33.3% | 1.00 | 0.97 | 0.94 | -0.1 | -0.3% | 3.5% |
| `fvg` | 4h | 34 | 50.0% | 1.99 | 1.93 | 1.88 | 1.8 | +8.3% | 2.5% |
| `reversal_zone` | 4h | 33 | 60.6% | 1.21 | 1.16 | 1.11 | 0.4 | +1.1% | 1.4% |
| `random` | 4h | 17 | 41.2% | 2.00 | 1.88 | 1.78 | 0.7 | +2.0% | 2.2% |
