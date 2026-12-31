# The 15m SL1 bot by itself at 0.5% risk

Asked by Uday, 31 Dec 2026: leave the 5m Trend (dip) bot out and test only the 15m bot. Run: `python -m goldbot.sl1_alone`.
Rules as in `mt5/GoldScalpSl1Demo.mq5` v1.30 (ADX 25 and DI filter, 8% cost limit), HistData prices to 13 Nov 2026, BrightFunded costs. Nothing was tuned. Totals are without compounding.

| Period | Bots | Trades | Won | Profit factor | Total | Deepest fall |
|---|---|---|---|---|---|---|
| 2026 | 15m only | 114 | 30% | 1.11 | +4.4% | 7.0% |
| 2026 | both, one trade at a time | 332 | 49% | 1.19 | +15.9% | 9.4% |
| 2022-2026 | 15m only | 494 | 30% | 1.08 | +13.5% | 12.3% |
| 2022-2026 | both, one trade at a time | 902 | 42% | 1.09 | +24.6% | 16.5% |
| 2009-2026 | 15m only | 858 | 29% | 1.04 | +12.6% | 17.0% |
| 2009-2026 | both, one trade at a time | 1319 | 39% | 1.08 | +30.8% | 16.5% |

- 15m only by year: 2022 +1.1%, 2023 -0.9%, 2024 +11.7%, 2025 -2.7%, 2026 +4.4%. Most of the profit since 2022 is from 2024.
- Average win +1.3%, average loss -0.5%. Longest losing streak since 2022: 15 trades. Worst day -1.7%.
- Counting open losses too, the deepest fall is 7.5% in 2026 and 12.2% in 2022-2026 (this count compounds).
- With JustMarkets-like costs: 2026 +4.8%, 2022-2026 +5.9% (more trades pass the cost limit in the quiet years and lose). At double costs: +3.4% and +3.8%.
- t is 0.5 to 0.8, so this is not proof of an edge.

## Accounts opened each month since January 2022, target +8%, 0.5% risk

| Limits | Accounts | Reached +8% first | Hit a limit first | Still open | Median time to +8% |
|---|---|---|---|---|---|
| Firm: 8% total, 4% daily | 59 | 43 | 5 | 11 | 281 trading days |
| Bot's own stops: 6% total, 3% daily | 59 | 29 | 24 | 6 | 235 trading days |

The accounts overlap, so they are not 59 independent tries. At 0.25% risk none hit a limit, 16 reached +8% and 43 were still open.
The bot's safety stops and 3% daily profit cap are not part of the totals in the first table.
