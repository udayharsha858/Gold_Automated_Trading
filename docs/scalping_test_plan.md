# Scalping test plan

Written and committed before any result was seen. 6 ideas x 3 timeframes (5m, 15m, 30m) = 18 combinations, one set of
settings each. No settings will be changed after seeing results.

| Idea | Entry (at the next bar's open after a bar closes) | Exit |
|---|---|---|
| `asia_fade` | Close outside Bollinger(20, 2), 19:00-02:00 New York: trade back towards the average | Average at entry; stop 2 ATR; 24 bars; 03:00 |
| `trend_pullback` | RSI(2) below 10 in a 4h up trend (mirror for sells), 03:00-16:00 | Target 1.5 ATR; stop 2 ATR; 24 bars; 16:30 |
| `ny_range` | First close outside the 08:00-09:00 New York range, 09:00-12:00, with the 4h trend | Target 2R; stop at the other side; 16:00 |
| `momentum` | Close beyond the previous 20-bar high/low, 03:00-12:00, with the 4h trend | Target 3 ATR; stop 1.5 ATR; 16:00 |
| `spike_fade` | Bar range over 3 ATR closing in its outer quarter, 03:00-16:00: trade against it | Target half the bar; stop the same distance; 12 bars; 16:30 |
| `day_level_sweep` | Bar goes past yesterday's high/low and closes back inside, 03:00-16:00, once per side per day | Target 2R; stop 0.25 ATR past the bar; 16:00 |

The 4h trend is the rule already used: close against EMA 50 and against the close 20 bars earlier, completed bars only.

Costs: $0.30 spread plus $0.10 slippage per market or stop fill; doubled as a stress test. Also shown without costs, to
see whether there is anything there at all. Risk 0.5% a trade, position value at most 10 times the account.

- **Choose on 2009-08 to 2018-12:** profit factor at least 1.10 at normal costs, above 1.00 at double costs, at least 300
  trades, and t at least 2.8 on the average result (the level 18 tries call for).
- **Check on 2019-01 to 2026-11:** profit factor at least 1.10 at normal costs, above 1.00 at double costs, t at least 1.7.

A combination passes only if it meets both. All results are reported, not only the good ones.
