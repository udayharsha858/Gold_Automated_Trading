# No SL1 trades against the 30m and 1h trend

Uday's wish (31 Dec 2026): the 15m SL1 bot must not trade against the trend. Against = 30m and 1h both point the other way. With the trend and unclear stay allowed.
`python -m goldbot.no_against`, BrightFunded costs, 8% cost limit, 0.5% risk without compounding, to 13 November 2026.

| Bots | Rule | 2009-2021: total | Fall | Losses in a row | 2022-2026: trades | Won | PF | Total | Fall | Losses in a row | 2026: total | Fall | Losses in a row |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| SL1 alone | before | -1.0% | 17.0% | 16 | 494 | 30% | 1.08 | +13.5% | 12.3% | 15 | +4.4% | 7.0% | 14 |
| SL1 alone | trend checked at the signal | +10.4% | 14.2% | 9 | 363 | 29% | 1.03 | +4.4% | 11.6% | 15 | -2.1% | 8.5% | 9 |
| SL1 alone | **checked while the order waits** | +4.3% | 15.8% | 10 | 272 | 29% | 1.05 | +4.6% | 13.6% | 14 | +0.7% | 4.0% | 8 |
| SL1 alone | both checks | +6.8% | 17.6% | 11 | 293 | 29% | 1.04 | +4.5% | 13.0% | 14 | -4.2% | 7.8% | 9 |
| Both bots | before | +6.1% | 15.1% | 16 | 902 | 42% | 1.09 | +24.6% | 16.5% | 15 | +15.9% | 9.4% | 8 |
| Both bots | trend checked at the signal | +15.2% | 11.2% | 9 | 804 | 44% | 1.08 | +18.9% | 12.0% | 15 | +9.0% | 8.7% | 6 |
| Both bots | **checked while the order waits** | +8.9% | 15.0% | 11 | 732 | 45% | 1.07 | +13.4% | 13.2% | 16 | +10.8% | 7.9% | 5 |
| Both bots | both checks | +11.6% | 16.1% | 11 | 749 | 45% | 1.07 | +14.8% | 15.1% | 16 | +4.9% | 8.9% | 6 |

- **Built: checked while the order waits (v1.40; since v1.50 the choice "Skip them" of `InpAgainst`, where half the risk is the default).** Checked only at the signal, 80 of 363 trades since 2022 still opened against the trend,
  because the trend turned while the order waited. The order is taken away while the trend is against it and comes back if the trend changes before price touches SL1.
- **It earned less in 2022-2026** and a little more in 2009-2021. No difference is large enough to prove anything (t of every version is 1.2 or less).
- **Losing runs do not go away:** 14 to 16 in a row in 2022-2026 with every version. In 2026 alone they were shorter.
