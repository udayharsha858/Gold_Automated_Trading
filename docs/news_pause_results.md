# News pause: test on past prices

Uday's rule (31 Dec 2026): from 5 minutes before to 5 minutes after red folder news neither bot opens a trade or places an order, and an open trade is not changed. A waiting SL1 limit order stays.

Both demo bots together, 0.5% risk, half of it against the 30m and 1h trend, BrightFunded costs. Run: `python -m goldbot.news_pause`.

```
red US news: 10 waiting SL1 orders filled inside a pause, together -0.20%
every day: 70 waiting SL1 orders filled inside a pause, together -1.86%
     span       pause  trades  won_%   PF  total_%  deepest fall_%  losses in a row  worst month_%
2022-2026    no pause     902     42 1.11     24.5            10.6               15           -3.6
2022-2026 red US news     898     42 1.11     24.8            10.1               15           -3.6
2022-2026   every day     845     41 1.12     24.5            12.4               15           -5.3
     2026    no pause     332     49 1.20     14.6             7.9                8           -3.6
     2026 red US news     332     49 1.20     14.6             7.9                8           -3.6
     2026   every day     301     47 1.14      9.7             6.4                7           -5.3
```

* Covered with their real dates since 2022: jobs report, CPI, PPI, retail sales, GDP, PCE prices, the Fed's rate decision, press conference and minutes. Not covered: speeches of the Fed chair, and the
  extra news that MT5 calls high impact (ISM, JOLTS, ADP, jobless claims, oil stocks). A few GDP and PCE releases came at 10:00 instead of 8:30 after the 2025 shutdown; the test takes 8:30 for all.
* "every day" pauses at each usual news time on every day. It is far more than the bots do.
* Without the pause 14 of 902 trades opened inside it. So the pause changes almost nothing here, for better or worse. The differences are chance.
* The test uses the usual spread and slippage. Real spreads widen at the news and stops slip, so the test cannot show the main thing a pause protects from. An SL1 order left waiting still has that risk: 10 filled
  inside a pause, together -0.2%.
* Past prices, no guarantee.

## MT5's calendar and Forex Factory's red folder

Compared on 31 Dec 2026 with Forex Factory's red US events of October 2026 to January 2027.

| Red on Forex Factory | MT5 |
|---|---|
| Jobs report (jobs, wages, unemployment), CPI, PPI, retail sales, core PCE, Fed rate, press conference | high |
| GDP | no level seen on the web page |
| FOMC minutes | medium, so the bots add them |
| Speeches of the Fed chair | no level seen, so the bots add every event with `fed-chair` in its code (code not confirmed) |
| Congressional elections | not checked |

MT5 also calls these high, which are orange or yellow on Forex Factory: ISM manufacturing and services, JOLTS, ADP, jobless claims, oil stocks. So the bots pause somewhat more often than the red folder.
