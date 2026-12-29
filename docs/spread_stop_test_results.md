# Results: moving the stop by the spread

Plan: `docs/spread_stop_test_plan.md`, committed before the run. Code: `goldbot/spread_stop.py`. BrightFunded costs, 0.25% risk with the lot size cut to fit the wider stop.

| Rule | Version | Trades 2022-26 | Wins | Losing stops | Avoided | Average loss, $ of gold | PF 2022-26 | PF 2009-26 | PF 2009-18 | PF 2019-26 |
|---|---|---|---|---|---|---|---|---|---|---|
| Trend | now | 1756 | 872 | 877 | | 5.74 | 0.95 | 0.74 | 0.67 | 0.85 |
| Trend | + spread ($0.20) | 1739 | 880 | 851 | 16 | 5.98 | 0.95 | 0.75 | 0.67 | 0.85 |
| Trend | + all costs ($0.48) | 1720 | 897 | 814 | 44 | 6.32 | 0.98 | 0.76 | 0.68 | 0.87 |
| Trend | skip above 8% | 528 | 290 | 237 | | 11.91 | 1.11 | 1.09 | 1.11 | 1.09 |
| SL1 | now | 650 | 187 | 463 | | 12.54 | 1.01 | 0.93 | 0.88 | 0.99 |
| SL1 | + spread ($0.20) | 647 | 189 | 458 | 3 | 12.79 | 1.01 | 0.92 | 0.88 | 0.98 |
| SL1 | + all costs ($0.48) | 641 | 190 | 451 | 4 | 13.10 | 1.01 | 0.94 | 0.89 | 1.00 |
| SL1 | skip above 8% | 494 | 147 | 347 | | 15.01 | 1.08 | 1.04 | 0.94 | 1.07 |

"Avoided" counts the losing stop hits of the present rule that did not lose at the stop in the new version, for signals traded in both.

- **Stop moved by the spread:** 2% of Trend's and under 1% of SL1's losing stops are avoided. The smaller lot makes every win smaller, which uses up the gain. It does not meet the plan's
  condition for either rule. Moving it by all costs does meet it, but by 0.01-0.02, and the rules still do not make money over 2009-2026.
- **Skip:** a higher profit factor in both periods for both rules. Trend and SL1 together over 2022-2026: PF 1.09, +13.0% (now 0.97, -8.9%), 1,022 trades. By year:
  +1.5, -0.5, +7.8, -4.6, +8.8%. Over 2009-2026 PF 1.05.
- **Not proof:** the skip rule was suggested after seeing the 2022-2023 losses, and t is 0.8. In 2009-2018 it leaves only 53 Trend trades.
- **Other limits, looked at afterwards:** Trend's PF over 2009-2026 is 1.05-1.23 for every limit from 4% to 12%, so 8% is not a lucky number. SL1 is 1.04-1.13 up to 8% and 0.97 at 10%.
- **Skip and wider stop together:** no better (Trend 1.09, SL1 1.03 over 2009-2026).
- **Trades a week in 2026** with the skip, middle week: 8 for both rules (8 of 10 weeks 5 to 13). In quiet years, such as 2023, about one a week.

BrightFunded's commission is still from a review site (0.0010% a side). It is $0.08 an ounce for a full trade at a gold price of $4,000.
