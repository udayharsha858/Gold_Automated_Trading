# Test plan: Uday's scalping rules (stop 10, target 15)

Written and committed before any result was seen. 6 entries x 3 charts (5m, 15m, 30m) x 2 exits = 36 combinations.
No settings will be changed after seeing results.

**Entries**, at the open after a candle closes, 03:00-16:00 New York, only with the 4h trend (close against EMA 50 and
against the close 20 bars earlier). Buy rules shown, sells mirrored.

| Entry | Rule |
|---|---|
| `retest` | A close above the previous 20-candle high; within 12 candles price comes back to that level and closes above it |
| `pullback` | EMA 20 above EMA 50; candle touches EMA 20, closes above it and closes up |
| `fibonacci` | Swing up of at least 3 ATR inside 40 candles; candle's low is in the 50%-61.8% zone and it closes up |
| `engulfing` | Up candle whose body covers the previous down candle's body, at least half an ATR |
| `sweep` | Candle goes below the previous 20-candle low and closes back above it |
| `ema_cross` | EMA 9 crosses above EMA 21 |

`random` is not a candidate: it enters on one candle in 20, in the trend direction, to show what the exits do by themselves.

**Exits.** One point is $1 of gold price. Everything is closed by 16:30 New York. One trade at a time.

- `fixed`: stop 10, target 15.
- `hold`: stop 10. When +10 is reached, look at the 5-minute candle in which that happened. If it closes in the trade's
  direction and still at +10 or better, the trend is taken as continuing: the target is dropped, the stop goes to at least
  entry + 0.50 (covers costs) and follows 10 points behind the best price, updated every 5 minutes, never back.
  Otherwise the trade is closed there.

**Costs:** $0.30 spread, $0.10 slippage per market or stop fill; doubled as a stress test. Risk 0.5% a trade, position at
most 10 times the account. Returns also use the 2% daily loss stop and the 3% daily profit cap. Trades are followed on
1-minute prices; if one minute touches both stop and target, the stop counts.

**To pass**, both of these:

- 2009-08 to 2018-12: profit factor at least 1.10, above 1.00 at double costs, 300 trades or more, t at least 3.0 (36 tries).
- 2019-01 to 2026-11: profit factor at least 1.10, above 1.00 at double costs, t at least 1.7.

**Also shown, not used to pick a winner:** 2026 alone; sizes scaled with price (stop 0.25%, target 0.375%, which is 10 and 15
at $4,000), because $10 was 1% of the price in 2009; and the other meaning of a point, $0.10 (stop $1, target $1.50).
