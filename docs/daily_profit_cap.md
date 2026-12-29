# Daily profit cap of 3%

When the day is up 3% (open profit included, counted from the equity at the end of the day before) the trade is closed
and nothing new opens until the next day. Days end at 17:00 New York. It is a limit, not a target: risk stays at 0.5% a
trade. Run: `python -m goldbot.profit_cap`. August 2009 to November 2026, after normal costs:

| Rules | Days that reached 3% | Return without | Return with | Largest drawdown |
|---|---|---|---|---|
| 18 scalping tests | none in 14 of them, 1 to 37 days in the other 4 | all lose | all lose | - |
| Trend 1h | 9 of 4508 | +55.4% | +54.1% | 25.1% both |
| Trend 4h | 1 of 4508 | +29.2% | +30.1% | 10.4% both |
| Trend 1D | 0 | +6.3% | +6.3% | same |

So at this risk the cap hardly ever acts, and it does not turn losing rules into winning ones.

It is on at 3% in `gold_trend_auto.pine` and both MT5 bots (`InpDailyProfit`, 0 turns it off), and off by default in Python
(`RiskConfig.daily_profit_cap`). MT5 and TradingView use a take profit order at the price that brings the day to 3%, so it
does not wait for a candle to close. `gold_trend.pine` and `gold_breakout.pine` do not have it.

Checks: with a cap low enough to act often, the MT5 bots match Python on every trade in the simulator (0.2% on 1D, 0.4% on 4h).
On 4h, 2009-2026, the TradingView script and Python both make 820 trades with one capped day at 3%. At 0.5% the script makes
1058 against 1072: it counts closing costs differently by $0.50 an ounce, and handles gaps at entry differently.
