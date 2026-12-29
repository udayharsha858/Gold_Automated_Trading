# Test plan: hold only while the move continues

Written and committed before any result was seen, after the fixed 10/15 results (`points_test_results.md`), which are the
baseline. Uday's rule: 10 points was an example; hold while there is movement, otherwise close, even around +$5.

Same 6 entries, hours, 4h trend, costs, daily rules and 1-minute prices as `points_test_plan.md`. Only the exit changes.
R is the first stop distance.

1. The first stop is R away. There is no fixed target.
2. Once the trade has been +0.5 R in profit, look at the close of every 5-minute candle (from the one in which that happened).
   **The move continues if price has gone at least 1 ATR in the trade's direction over the last 6 five-minute candles (30
   minutes).** ATR is the 20-candle average true range of 5-minute candles. If not, close: "momentum faded".
3. At the close of a 5-minute candle after +1 R has been reached, the stop goes to at least entry + 0.50 and follows R behind
   the best price, never back.
4. Everything closes by 16:30 New York.

R is tested two ways, so that the effect of the exit can be told apart from the effect of the stop size:

- `$10`: same stop as the baseline.
- `volatility`: 1/9 of the 20-day average true range up to the day before. That is roughly $10 at late 2026 volatility.

6 entries x 3 charts x 2 stops = 36 more combinations. With the 18 and 36 before, 90 in all, so t must be at least **3.3**
in 2009-2018. The other limits are unchanged: profit factor at least 1.10 and above 1.00 at double costs in both periods, 300
trades or more in the first, t at least 1.7 in 2019-2026. Nothing will be changed after seeing results.
