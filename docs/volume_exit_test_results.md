# Results: volume decides between closing in the middle and holding

Plan: `docs/volume_exit_test_plan.md`, committed before the run. Code: `goldbot/volume_exit.py`. v1.30 demo rules, 8% cost limit, BrightFunded costs, 0.5% risk without compounding,
March 2009 to 13 November 2026. R = the trade's risk (a full stop loss with costs is -1 R).

**None of the 13 new versions passes.** No reading of volume could tell the turns that come back to the stop from the ones that go on to the target. The bots stay unchanged.

## The far target on MT5

- **5m Dip bot:** it has no fixed target. The TP on the chart is the price at which the day's profit reaches 3%. At 0.5% risk that is about 6 times the stop distance (with a $10 stop, about $60 away).
  The trade is not expected to get there. The bot normally closes earlier, when movement gets weak (half of its trades), and moves the stop to the entry plus $0.50 once the gain equals the risk.
- **15m SL1 bot:** its TP is TP2, about 2.7 times the stop distance, or the 3% daily profit price if that is closer. Nothing closes or protects the trade in between, except the account's loss limits.

## How often does a 15m trade come back to the stop?

| Period | Trades | Were +1 R or more | Of these, reached TP2 | Of these, came back to the stop |
|---|---|---|---|---|
| 2009-2026 | 858 | 447 | 248 (55%) | 198 (44%) |
| 2022-2026 | 494 | 254 | 145 (57%) | 108 (43%) |
| 2026 | 114 | 57 | 33 (58%) | 23 (40%) |

So the worry is right: more than 4 in 10 come back. But the others earn about 2.6 R each, and that pays for them.

## 15m SL1 bot

| Exit | Won | Average win | PF 2009-18 | PF 2019-26 | PF 2022-26 | PF 2026 | Total 2022-26 |
|---|---|---|---|---|---|---|---|
| **now: hold to TP2** | 30% | 2.57 R | 0.95 | 1.07 | 1.08 | 1.11 | +13.5% |
| *Without volume* | | | | | | | |
| close at TP1 (tested before) | 36% | 1.72 R | 0.82 | 0.98 | 0.95 | 0.98 | -8.8% |
| stop to the entry at TP1 | 36% | 1.76 R | 0.92 | 1.02 | 0.98 | 1.02 | -2.5% |
| close at every turn | 49% | 1.05 R | 0.69 | 1.02 | 0.99 | 1.13 | -2.1% |
| *Close at a turn only if volume says so* | | | | | | | |
| climax: volume over 1.5 times normal | 37% | 1.75 R | 0.77 | 1.07 | 1.03 | 1.08 | +4.9% |
| fading: last hour's volume below normal | 46% | 1.20 R | 0.81 | 1.02 | 1.00 | 1.00 | -0.3% |
| delta: more down than up volume (for a buy) | 48% | 1.09 R | 0.72 | 1.01 | 0.97 | 1.14 | -3.9% |
| VWAP: closed on the wrong side of it | 48% | 1.04 R | 0.69 | 0.99 | 0.96 | 1.07 | -6.8% |
| profile: turned at yesterday's volume levels | 45% | 1.25 R | 0.79 | 1.02 | 1.00 | 1.10 | -0.4% |

Won, average win: 2022-2026. A turn = after at least +1 R, a 15m candle closes beyond the previous candle's far end against the trade, still in profit.
Closing in the middle wins more often, but each win is smaller, and the total is lower in 2022-2026 for all of them.

## 5m Dip (Trend) bot

| Exit when movement is weak | Won | Average win | PF 2009-18 | PF 2019-26 | PF 2022-26 | PF 2026 | Total 2022-26 |
|---|---|---|---|---|---|---|---|
| **now: always close** | 55% | 0.90 R | 1.11 | 1.09 | 1.11 | 1.22 | +12.5% |
| never close (stop, moved stop or end of day) | 48% | 1.13 R | 1.52 | 1.04 | 1.05 | 1.06 | +6.1% |
| close only if climax | 49% | 0.99 R | 1.04 | 0.93 | 0.95 | 1.00 | -5.8% |
| close only if fading | 53% | 1.01 R | 1.50 | 1.15 | 1.16 | 1.22 | +18.0% |
| close only if delta is against | 53% | 0.92 R | 0.91 | 1.05 | 1.06 | 1.19 | +7.4% |
| close only if on the wrong side of VWAP | 51% | 1.01 R | 1.44 | 1.02 | 1.04 | 1.11 | +4.6% |
| close only if turned at yesterday's volume levels | 49% | 1.13 R | 1.47 | 1.06 | 1.09 | 1.12 | +9.8% |

**Fading looks best but fails.** In 2009-2018 (53 trades now) it is below "never close", its t is 1.7, and on the 2,546 decision moments without the cost limit the effect turns the other way (t -1.5).

## The direct check: close or hold at the first decision moment

Average result per trade. A useful reading has a t of 3 or more. A negative t means holding was better exactly where the reading said "close".

| Reading | 15m: says close: close / hold | says hold: close / hold | t | t, all signals (1,037) | 5m: says close: close / hold | says hold: close / hold | t | t, all signals (2,546) |
|---|---|---|---|---|---|---|---|---|
| climax | 0.71 / 1.06 | 0.79 / 0.83 | -1.3 | -0.9 | 1.70 / 2.64 | 0.81 / 0.69 | -3.3 | -2.4 |
| fading | 0.76 / 0.75 | 0.80 / 0.95 | 0.8 | 0.8 | 0.74 / 0.60 | 1.09 / 1.25 | 1.7 | -1.5 |
| delta | 0.74 / 0.84 | 0.83 / 0.90 | -0.2 | -0.1 | 1.11 / 1.21 | 0.68 / 0.59 | -1.1 | 0.6 |
| VWAP | 0.56 / 0.71 | 1.01 / 1.03 | -0.7 | -0.9 | 0.49 / 0.23 | 1.00 / 1.06 | 1.8 | 1.9 |
| profile | 0.79 / 0.70 | 0.78 / 0.97 | 1.5 | 1.3 | 0.54 / 0.51 | 0.96 / 0.97 | 0.2 | 0.5 |

- Over all 15m turns (380), closing gives 0.78 R and holding 0.87 R on average (t 0.9). Close to equal, so neither is clearly right.
- **Climax points the opposite way.** A turn on very high volume was followed by a better result for holding than for closing, most clearly on 5m (only 37 trades with the cost limit). It is a
  hint, seen afterwards, not a rule.

## What could not be tested properly

- **Real institutional orders:** banks and brokers trade spot gold among themselves and nobody publishes those orders. Footprint, order flow and order book depth need paid COMEX data.
- **COMEX futures volume:** free 5m data covers only 60 days. With hourly volume since August 2024, 114 of the 15m turns could be checked, 22 with high futures volume: closing gave 1.03 R and holding 1.15 R there, 0.84 and 1.14 R
  at the others (t 0.4). No sign that it helps, but far too few to judge.
- **COT reports** come weekly, too slow for trades of some hours.
- **"Delta" is an estimate** from the colour of 1-minute candles, as in TradingView. All readings use HistData's tick volume, not JustMarkets' or BrightFunded's.

## How far to trust this

These prices have now seen more than 380 rules, plus those of a separate test of equal highs and lows today. A small gain in one table means little; the lack of any effect across both bots and with more trades says more.
Each version was run for one bot alone, not with both on one account.
