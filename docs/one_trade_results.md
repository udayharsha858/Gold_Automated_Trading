# One open gold trade at a time

Uday's rule (31 Dec 2026): before a trade opens, look whether a gold trade is already open on the account; if so, do not open it. Limit orders that wait already stay.
`python -m goldbot.one_trade` runs both demo rules on one account, with the 8% cost limit, BrightFunded costs and 0.5% risk a trade (without compounding).

| Period | Rule | Trades | Won | Profit factor | Total | Deepest fall |
|---|---|---|---|---|---|---|
| 2026 | off | 400 | 50% | 1.18 | +17.6% | 6.5% |
| 2026 | on | 332 | 49% | 1.19 | +15.9% | 9.4% |
| 2022-2026 | off | 1022 | 43% | 1.09 | +26.0% | 20.6% |
| 2022-2026 | on | 902 | 42% | 1.09 | +24.6% | 16.5% |
| 2009-2026 | off | 1462 | 40% | 1.06 | +25.4% | 20.6% |
| 2009-2026 | on | 1319 | 39% | 1.08 | +30.8% | 16.5% |

- About one trade in six less in 2026. The profit factor hardly changes. The falls are smaller over the long periods and larger in 2026, so the difference may be luck.
- Trend trades that ran beside an SL1 trade in 2022-2026: 139 without the rule, 10 with it (an SL1 order that was waiting already and filled).
- While a trade is open the SL1 bot places no new order. The signal waits, the order follows when the trade has closed, and the signal is dropped if price touches SL1 before that.
- The falls count closed trades only. A fall of 16.5% is past BrightFunded's 8% total limit.
