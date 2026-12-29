# Two accounts: costs, loss limits and lot sizes

No rule was changed or tuned. Rerun with `python -m goldbot.accounts`. Prices: HistData, August 2009 to November 2026.
Rules: `day_break` with the plain exit (5m, 15m) and the 4h trend rules.

## What was assumed

| | BrightFunded 2-Step Bright, $50,000 | JustMarkets Raw Spread, $500 |
|---|---|---|
| Spread | $0.20 (given by the account holder) | $0.04 (given by the account holder) |
| Commission per ounce, both ways | $0.08, from a review site's 0.0010% on metals. **Unconfirmed** | $0.06, from JustMarkets' own page ($3 a side per lot) |
| Slippage | $0.10 per market or stop fill, a guess | the same |
| Loss limits | 4% a day, 8% in all, fixed. From two review sites, **unconfirmed** | none |

Sources: [Tradetanto](https://tradetanto.com/learn/brightfunded-rules), [PropFirmRoom](https://propfirmroom.com/firms/brightfunded-review/),
[JustMarkets](https://justmarkets.com/trading/professional-accounts).

## Result at each account's costs, 2009-2026

| Rule | Account | Trades | Profit factor | Return at 0.5% risk | Deepest fall | Return at 0.25% | Deepest fall |
|---|---|---|---|---|---|---|---|
| 5m | BrightFunded | 2,229 | 0.98 | -15.4% | 43.2% | -7.1% | 24.2% |
| 5m | JustMarkets | 2,229 | 1.04 | +23.3% | 28.0% | +12.2% | 14.7% |
| 15m | BrightFunded | 2,027 | 0.96 | -20.9% | 45.2% | -10.3% | 25.7% |
| 15m | JustMarkets | 2,027 | 1.03 | +11.2% | 36.1% | +6.4% | 19.8% |
| 4h | BrightFunded | 820 | 1.18 | +29.8% | 9.7% | +14.3% | 4.9% |
| 4h | JustMarkets | 820 | 1.20 | +34.5% | 9.0% | +16.4% | 4.6% |

These are totals over 17 years, not yearly. None is statistically convincing (all t-values under 2). 2024-2026 alone was good
(5m +25.7% and +29.4% at 0.5% risk), but those years were picked out afterwards.

## Would the $50,000 account have broken its limits?

A new account opened at the start of each month, 196 in all, each followed for a year with whole 0.01 lots:

| Rule | Risk | Broken within a year | Middle result | Worst | Best |
|---|---|---|---|---|---|
| 5m | 0.5% | 33% | -2.9% | -13.7% | +17.5% |
| 5m | 0.25% | 1% | -1.4% | -7.0% | +8.3% |
| 15m | 0.5% | 24% | -2.1% | -16.9% | +16.4% |
| 15m | 0.25% | 1% | -1.0% | -8.7% | +8.0% |
| 4h | 0.5% | 0% | +1.1% | -5.7% | +11.1% |

- Every break was the 8% total limit; the 4% daily limit was never reached.
- None of the 23 accounts opened from 2024 on broke a limit, at either risk.
- Largest risk per trade that never broke: 0.20% on 5m and 15m, 0.55% on 4h (0.05% steps, without lot rounding).
- The 5m and 15m rules rarely reach a first target of 8% within a year at 0.25% risk (listed on a review site, unconfirmed).

Other programs at 0.5% risk, 5m / 15m / 4h: 1-Step (3% day, 6% trailing) 61% / 63% / 5%; 2-Step Classic (5%, 10%) 20% / 16% / 0%.

News: 205 of 2,229 entries on 5m and 120 of 2,027 on 15m were within 5 minutes of 8:30 am New York, when US jobs and inflation figures
come out. Funded accounts are said to forbid opening trades around major news. We have no news calendar, so real clashes were not counted.

## The $500 account at 0.01 lot

0.01 lot is 1 ounce, so a full loss is the stop distance plus costs. Average in 2026: 5m and 15m about $28, which is **5.5% of $500**;
4h about $125, which is **25%**. The largest 4h stop in 2026 was $376. At 0.5% risk, 0.01 lot needs about $5,500 on 5m and
15m, and about $25,000 on 4h.

One-year accounts, one opened each month, always 0.01 lot:

| Rule | Stops | Lost half | Emptied | Worst | Best |
|---|---|---|---|---|---|
| 5m | as they were | 0% | 0% | -36% | +133% |
| 5m | all as wide as in 2026 | 49% | 19% | all | +208% |
| 15m | as they were | 0% | 0% | -37% | +101% |
| 15m | all as wide as in 2026 | 48% | 16% | all | +195% |
| 4h | as they were | 1% | 0% | -47% | +284% |
| 4h | all as wide as in 2026 | 71% | 43% | all | +566% |

The second line of each pair is the one to go by: gold was far cheaper before, with stops of $3 to $8 on 5m until 2024. Broker
stop-outs near zero are not modelled.

## Defaults in `gold_scalp.pine`

Chosen by us: BrightFunded 2-Step Bright $50,000, 0.25% risk, $0.10 slippage, no new trade if the day could reach -3% or the account -6%
(counted from 29 December 2026), news pause off. If 0.01 lot risks more than the chosen share, the dashboard says TOO BIG.
