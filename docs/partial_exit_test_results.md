# Results: breakeven, closing half and trailing on the 15m SL1 bot

Plan: `docs/partial_exit_test_plan.md`, committed before the run. Code: `goldbot/partial_exit.py`. The 15m bot alone, v1.30 rules, 8% cost limit, BrightFunded costs, 0.5% risk without
compounding, March 2009 to 13 November 2026. R = the trade's first risk. Halfway to TP2 is about 1.36 R, TP1 about 1.8 R.

**No version is better than the present exit in both periods.** They shorten the runs of losses, but they earn less in 2022-2026. The present exit stays the best base.

## 2022-2026

| Exit | Trades | Real wins | Near zero | Losses | PF | Total | Deepest fall | Losses in a row | No real win in a row |
|---|---|---|---|---|---|---|---|---|---|
| **now: hold to TP2** | 494 | 30% | 0% | 70% | **1.08** | **+13.5%** | 12.3% | 15 | 15 |
| breakeven at halfway | 534 | 23% | 22% | 56% | 1.05 | +7.7% | 13.1% | 12 | 22 |
| breakeven at TP1 | 515 | 25% | 11% | 64% | 0.98 | -2.5% | 13.9% | 13 | 20 |
| half at halfway, rest to TP2 | 534 | 45% | 0% | 55% | 1.04 | +6.2% | 14.9% | 12 | 12 |
| half at TP1, rest to TP2 | 515 | 37% | 0% | 63% | 0.98 | -3.3% | 15.3% | 13 | 13 |
| half at halfway, rest trailing | 563 | 45% | 0% | 55% | 0.99 | -1.4% | 18.7% | 12 | 12 |
| half at TP1, rest trailing | 536 | 36% | 0% | 64% | 0.90 | -17.7% | 24.5% | 13 | 13 |

## 2026 and 2009-2021

| Exit | 2026: PF | Total | Deepest fall | Losses in a row | 2009-2021: PF | Total | Deepest fall | Losses in a row |
|---|---|---|---|---|---|---|---|---|
| **now** | 1.11 | +4.4% | 7.0% | 14 | 0.99 | -1.0% | 17.0% | 16 |
| breakeven at halfway | 1.13 | +4.4% | 6.3% | 12 | 0.97 | -3.7% | 18.4% | 8 |
| breakeven at TP1 | 1.02 | +0.9% | 6.5% | 13 | 1.00 | +0.6% | 18.9% | 13 |
| half at halfway, rest to TP2 | 1.10 | +3.4% | 6.2% | 12 | 0.96 | -4.4% | 16.3% | 8 |
| half at TP1, rest to TP2 | 0.98 | -0.6% | 6.5% | 13 | 1.01 | +0.6% | 18.3% | 13 |
| half at halfway, rest trailing | 1.08 | +2.9% | 8.5% | 12 | 0.95 | -6.1% | 18.8% | 8 |
| half at TP1, rest trailing | 0.93 | -3.0% | 9.7% | 13 | 0.95 | -5.8% | 23.0% | 13 |

A real win or loss is more than 0.1 R. A run of losses ends with a trade near zero, although nothing was earned; the last column of the first table counts those trades too.

## Why it does not help

- **Most losses never get halfway.** 609 of 858 trades lost, and 471 of them never reached halfway. No exit of this kind can touch those, so long losing runs remain.
- **Of the 387 trades that got halfway, 249 (64%) went on to TP2** and 138 came back to the stop. Holding there is worth 0.64 x 2.6 R - 0.36 x 1 R = about 1.3 R, the same as closing at halfway (about 1.3 R). Price has no
  clear direction at that point, so moving the exit changes how the result looks, not how much is earned.
- **Breakeven at halfway** on the same entries saved 133 losses and cut 49 TP2 wins. A saved loss is worth 1 R and a cut win costs about 2.6 R, so it comes out even (+0.01 R a trade, t 0.5). Trades freed
  earlier also let 62 more trades in, and those were worse.
- No difference has a t over 0.9 in favour of a new exit. In 2026 the largest one is against closing half at TP1 with trailing (t -2.0).

## With or against the 30m and 1h trend (present exit)

| Trend at the entry | 2009-2021: trades, PF, total | 2022-2026: trades, PF, total | 2026: trades, PF, total |
|---|---|---|---|
| with | 40, 0.73, -4.2% | 29, 2.41, +10.6% | 7, 2.00, +2.0% |
| against | 183, 0.92, -5.5% | 258, 1.03, +3.2% | 61, 1.16, +3.4% |
| unclear | 141, 1.18, +8.7% | 207, 1.00, -0.3% | 46, 0.94, -1.0% |

Trades against the trend are half of all trades and about break even (PF 0.99 over all years). They also hold the longest run of losses, 17 among themselves. "With the trend" looks strong since 2022, but it is
29 trades in five years and lost before that. The groups swap places between the periods, so this is no basis for a filter yet.

## The open demo trade (screenshot, 31 Dec 2026, 16:41 broker time)

Sell 0.13 lot at 3584.86, stop 3602.82 ($17.96 away), TP2 3536.11 ($48.75 away), +$34.84 at that moment. The stop costs about $233, TP2 pays about $634, before commission. Halfway is 3560.49 and TP1 3552.32.
It is a sell against a 30m and 1h uptrend. In 2022-2026, 258 trades were like that: 74 (29%) reached TP2. Of the 108 that got halfway, 74 (69%) reached TP2.

## Volume on top

No new exit beats the present one, so the volume test made on the present exit stands: `volume_exit_test_results.md`, no reading helped.

## How far to trust this

The present rule itself is not proven: PF 1.04 over 2009-2026. The 15m bot is tested alone here. Closing half needs at least 0.02 lots, so it would not work on the $500 account with 0.01 lots.
