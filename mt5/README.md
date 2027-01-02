# MT5 demo bots

- `GoldTrendDemo.mq5`: daily bars, about 8 trades a year.
- `GoldTrendDemo4h.mq5`: 4-hour bars, about 48 trades a year, plus a 2% daily loss limit. Written by
  `make_4h.py` from the daily bot: change that one, then run `python mt5/make_4h.py`.

Run one at a time. Everything below applies to both.

`GoldTrendDemo.mq5` trades the trend strategy inside MetaTrader 5. It uses the same rules as `goldbot/trend.py`
and `tradingview/gold_trend.pine`; change all three together. It refuses to start on a real account.

It is an MT5 Expert Advisor because the official Python package only has Windows builds, while Expert Advisors
run in MT5 on Mac and Windows.

Tested in a simulated MT5 (`tests/test_mt5.py`). On 2009-2026 prices without costs, trades start on the same bar as
Python in 141 of 141 cases (1D) and 819 of 819 (4h). Neither has been compiled in MetaEditor yet.

- **AUTO button:** starts OFF. OFF shows the signal and removes waiting orders; an open trade is still managed.
- **Stop loss:** sent with every order, so it stays at the broker if MT5 closes. Trailing needs MT5 running.
- **Size:** at most 0.5% of the balance at risk. If 0.01 lot risks more than that, no order is placed.
- **Daily profit cap:** at +3% on the day the trade closes and nothing opens until tomorrow. `InpDailyProfit`, 0 turns it off.
  See `docs/daily_profit_cap.md`.
- **Why a trade closed:** the text on the chart shows the last closed trade, its result and the reason, and an alert says so.
- **Safety stop:** no new trades after a 10% fall from the peak balance. `InpResetSafety` restarts it. The 4h rules came close in the
  backtest, with a 9.7% fall by December 2019.
- **Passwords:** log in inside MT5 only. None belong in this repository.

# GoldScalpDemo.mq5 (5m and 15m scalping)

Same rules as `tradingview/gold_scalp_mtf.pine` and `strong_break` with the `wide` exit in `goldbot/confluence.py`; change all three
together. **Demo only, no edge proven:** at BrightFunded costs and 0.25% risk the backtest is -2.9% on 5m and -16.2% on 15m over
2009-2026 (`docs/confluence_test_results.md`).

- **Chart:** gold, 5m or 15m. The bot reads 30m, 1h and daily history by itself.
- **Trades:** at most one in 03:00-06:00 and one in 08:00-12:00 New York time. Closed at 16:30 New York.
- **Hold time:** the target is placed only after 60 seconds (`InpHoldSeconds`). The stop loss is at the broker from the start, so a
  stop-out can still happen sooner.
- **Prop accounts:** a real account is refused. If the broker or server name contains "bright", the bot shows signals and never trades.
- **AUTO button:** starts OFF. OFF still manages an open trade.
- **Limits:** risk 0.25% a trade, day closed at +3%, no new trade once it could take the day past -3% or the account past -6%.
- **Broker clock:** the chart text says what the time in New York should be. If it is wrong, change `InpServerAhead` (hours the
  broker's clock is ahead of New York, usually 7).

Tested in the simulated MT5 (`tests/test_mt5_scalp.py`). On real 2009-2026 prices without costs, 1,784 of Python's 1,803 trades on 5m and
1,756 of 1,762 on 15m open in the same minute, side and price; the rest are around gaps in the price data. Not compiled in MetaEditor yet.

# One week demo test: GoldScalpDipDemo.mq5 (5m) and GoldScalpSl1Demo.mq5 (15m)

Two rules are on, each with its own bot id, and 0.5% risk a trade (Uday, 31 Dec 2026). **Demo only, none is proven.** Expected from our test at BrightFunded costs, with the 8% cost limit, before the rule of one open trade:

| Rule | Bot, chart | Trades a week in 2026: usual (range) | Won 2024-2026 | Profit factor 2024-2026 | 2009-2026 |
|---|---|---|---|---|---|
| Trend | Dip, 5m | 6 (3 to 10) | 55% | 1.09 | 1.09 |
| SL1 touch, ADX and DI filter | Sl1, 15m | 2 (1 to 4) | 30% | 1.10 | 1.04 |
| Both together | | 8 (5 to 13) | 44% | 1.10 | 1.06 |

In 2026, eight of ten weeks ended between -0.5% and +1.8% at 0.25% risk (about double at 0.5%), and half of the weeks made money, so one week shows whether the bots work, not whether the rules earn. The cost limit
was chosen after seeing which years lost, so these numbers are flattering (`docs/spread_stop_test_results.md`).

**Cost limit, since 29 Dec 2026:** a signal is skipped when the broker's spread at that moment plus `InpExtraCost` ($0.28 for commission and slippage) is over 8% of the stop
distance. With a $0.20 spread the stop must be at least $6.00 away. The chart shows the present share, and the Experts tab lists each skipped signal. `InpMaxCost` = 0 switches it off.

**Trades against the trend, since 31 Dec 2026 (Sl1 bot v1.50):** `InpAgainst` says what happens while 30m and 1h both point against a trade: half the risk (the default, 0.25% at 0.5%), skip them, or
full risk. The trend is read at each 15m candle close while the order waits, and the order is sent again with the right size when it changes. An open trade keeps its size. In the test over 2022-2026 with both
bots, half the risk gave +24.5% with a deepest fall of 10.6%, full risk +24.6% with 16.5%, and skipping +13.4% with 13.2% (`managed_against_test_results.md` in the project files, `docs/no_against_results.md`).

**One open trade, since 31 Dec 2026 (v1.30):** no bot opens a trade or places a new order while any gold trade is open on the account, also one of the other bot or one opened by hand.
An SL1 order that waits already stays and may fill beside a Trend trade. In the test this takes away about one trade in six and leaves the profit factor as it was
(`docs/one_trade_results.md`). `InpOneTrade` = false switches it off.

**News, since 31 Dec 2026 (both bots v1.60):** from 5 minutes before to 5 minutes after high impact US news no bot opens a trade or places an order, and an open trade is not changed. Its stop and target stay at the
broker, and the loss limits of the account still work. An SL1 order that waits already stays and may fill. The times come from MT5's own calendar, so no web address has to be allowed. The chart shows the next news.
The strategy tester has no calendar, so there is no pause there. Test and comparison with Forex Factory: `docs/news_pause_results.md`. The settings are the same in both bots:

| Setting | Choices, the default first |
|---|---|
| `InpNewsPause` | true, false |
| `InpNewsLevel` | high impact only; high and medium; all |
| `InpNewsCurrencies` | USD; any list such as `USD,EUR`; `ALL` |
| `InpNewsBefore`, `InpNewsAfter` | 5 and 5 minutes, 0 to 120 |
| `InpNewsNew` | no new trades; trade as usual |
| `InpNewsOpen` | no changes; manage as usual; close before the news (not before the minimum trade duration) |
| `InpNewsOrder` | leave the waiting limit order; remove it and put it back afterwards (15m bot only) |
| `InpNewsUnknown` | if the calendar cannot be read: trade as usual with a warning; no new trades and no waiting orders |

BrightFunded's rule for **funded** accounts is stricter than the defaults: a limit order that fills, and a stop or target that is hit, inside those 10 minutes count too, and the profit of that trade is taken away
(help.brightfunded.com, article 9241694, read 31 Dec 2026). The challenge phases have no news rule. For a funded account use "close before the news" and "remove".

## Update a running bot

1. Best with no gold trade open. Copy the new `.mq5` file over the old one in MQL5 > Experts, open it in MetaEditor and press Compile (F7). The bot on the chart restarts by itself.
2. Look at the chart text: it must say `Risk 0.50% a trade`, and the button `AUTO: ON`. If not, set `InpRiskPercent` and `InpAutoAtStart` with F7. Both are the defaults of v1.30.
   Settings you changed yourself, such as `InpServerAhead`, are worth checking too: MT5 may put the defaults back.
3. A limit order that waits is lost in the update from v1.20. From v1.30 the bot puts it back after a restart, unless price touched SL1 or TP1 in between.

## Set up on a Mac or Windows

1. Install MetaTrader 5 from metatrader5.com and log in to a **demo** account of the hedging type, with $50,000 like the prop account. On accounts whose company or server name looks like a
   prop firm (BrightFunded, FTMO, The5ers, or words such as "funded" and "prop") the bots only show signals.
2. File > Open Data Folder, then MQL5 > Experts. Copy both `.mq5` files there.
3. Open MetaEditor (F4), open each file and press Compile (F7). It must say 0 errors.
4. Open two gold charts, one 5m and one 15m. Drag `GoldScalpDipDemo` to the 5m chart and `GoldScalpSl1Demo` to the 15m chart, and allow algo trading in the window that opens.
5. Turn on Algo Trading at the top. The AUTO button on each chart starts ON (`InpAutoAtStart`); press it to stop new trades.
6. The Mac must stay awake with MT5 open. Open trades keep their stop loss at the broker, but nothing else happens while MT5 is closed.

The Other rule is off since 29 Dec 2026, Uday's choice: it lost in each of the years 2022 to 2026 (profit factor 0.84). `InpAllSignals` = true in the Dip bot's settings (F7 on the
chart) switches it on, for about 15 more trades a week.

## Prop firm settings

F7 on the chart, section PROP FIRM RULES. **Set the same values in both bots.** The defaults are BrightFunded's own rules for 2-Step Bright
([evaluation rules](https://help.brightfunded.com/en/articles/18450320-2-step-bright-evaluation-rules), [daily loss](https://help.brightfunded.com/en/articles/12291765-how-does-my-daily-permitted-loss-work), read 29 Dec 2026).
For another firm, copy the values from its rules page.

| Setting | BrightFunded 2-Step Bright | Meaning |
|---|---|---|
| `InpStartBalance` | 0 | Starting balance. 0 = the balance when the bot first runs, right only if the account has not traded yet |
| `InpDailyLimit` | 4 | Daily loss limit, %. 0 = the firm has none |
| `InpDailyFrom` | higher of both | Counted from the balance, the equity or the higher one at the start of the day |
| `InpDailyOf` | starting balance | 4% of the starting balance ($2,000 on $50,000), or of the day's first amount |
| `InpResetHour`, `InpResetMinute` | 1:00 | Start of the firm's day in **broker time**. BrightFunded: 23:30-23:59 in Central Europe, which is 1:00 on a broker clock 7 hours ahead of New York |
| `InpClock` | broker time | In which time the hour above is. *UTC*: the bot works out the broker's clock from the computer's clock, for the firm's day and for New York time (`InpServerAhead` is then not used) |
| `InpTotalLimit` | 8 | Total loss limit, %. 0 = none |
| `InpTotalType` | fixed | Fixed, or trailing from the highest end-of-day balance or from the highest equity |
| `InpTrailStops`, `InpHighest` | no, 0 | For trailing limits: whether the limit stops rising at the starting balance, and the highest value so far if the account is already in use |
| `InpSafety` | 25 | The bots stop this share of the limit earlier: at 3% and 6% instead of 4% and 8% |
| `InpDailyProfit` | 3 | Close the day at this profit, % |
| `InpProfitTarget` | 8 | The firm's profit target, % of the starting balance. Only for the consistency rule |
| `InpConsistency` | 0 | Consistency rule: the day ends at this share of the profit target. 0 = the firm has none |
| `InpConsistencyWay` | fixed | *Payout plan*: below the starting balance a day ends at `InpCapBelow` dollars (0 = no cap); from there on at the best day so far. At best day / `InpConsistency` above the starting balance (25% = four times the best day), with `InpPayoutDays` trading days and at least `InpPayoutLeast`, the bots stop and alert. Once the money is withdrawn they start again and count from there |
| `InpRiskPercent` | 0.5 | Risk for each trade, % |
| `InpRiskAbove` | 0 | Risk from the starting balance on, %. 0 = the same. Below it again, the first risk returns |
| `InpHoldSeconds` | 60 | Minimum trade duration. The bot's own exits and the profit target wait for it. If the firm fails trades shorter than 60 seconds, 65 is safer than 60 |
| `InpFirstStop` | real stop from the start | The stop loss during the minimum duration, see below |
| `InpWideStop` | 3 | The emergency stop is this many times as far away as the real one |
| `InpWideMost` | 0 | The emergency stop comes nearer when it could lose more than this, % of the starting balance. 0 = off |
| `InpNoHedge` | false | For firms that forbid hedging: the waiting order is taken away while another gold trade is open, and the Trend bot takes it away before it opens a trade. It comes back afterwards unless price touched SL1 or TP1 |
| `InpReopenSeconds` | 0 | No new trade this many seconds after a gold trade closed |

- **Before a trade:** it is refused if the account could then fall to the safety level with every open trade and waiting order on the account at its stop, whichever bot or person placed them.
- **During a trade:** once a second each bot compares the account's equity, open profit and loss included, with the safety level. At that level it closes its own trades and cancels its order,
  also before the minimum duration. It does not touch trades opened by hand. In a price gap or with MT5 closed, a loss can go past the level.
- The chart shows the equity, the levels at which the bot stops and the firm's own levels. Compare them with the firm's dashboard.
- **Stop loss and the minimum duration, since 1 Jan 2027 (v1.70):** some firms fail an account when a trade closes within 60 seconds, by stop, target or hand. `InpFirstStop` has three choices:
  *real stop from the start* (default, safest; a stop can close a trade within 60 seconds), *wide emergency stop first* (three times as far, the real stop follows after the minimum duration), *no stop until the minimum
  duration*. With the last one **nothing protects the trade if MT5, the server or the internet stops**. With both, a loss in the first minute can be bigger than the planned risk, up to three times with the wide stop.
  If price is past the real stop when the time is up, the bot closes the trade then. The real stop is put in place also during a news pause. The lot size always comes from the real stop. The bots' own loss level waits
  for the minimum duration too, unless half the safety margin is used up. A trade closed by hand cannot be held back.
  On the past prices of 2022 to 2026 about 10 of 898 trades hit their stop within the first minute or two.
- **Consistency, since 1 Jan 2027 (v1.70):** $50,000, 8% target and 40% give at most $4,000 x 40% = $1,600 a day. The profit of every trade on the account counts, whichever bot or person opened it. At the limit the
  bots close their trades, take a waiting order away and wait for the firm's next day. The lower of this limit and `InpDailyProfit` ends the day ($1,500 here). The chart shows today's profit, the best day and its
  share of the total profit. Firms count differently: FTMO's 1-Step compares the best day with the sum of the profitable days, others with the total profit or the target, so compare with the firm's dashboard.
  The smaller the daily limit, the more it cuts the few big wins that pay for the losses (`docs/consistency_results.md`).

## FundYourFX Instant Classic, v1.90 (1 Jan 2027)

`python mt5/make_set.py <folder>` writes a settings file for each bot (F7 > Inputs > Load), with the name MT5 shows above each setting. The 15m bot also gets `InpSameDay`: it closes at 16:30 New York time like the 5m bot and places no order until 18:00. If the market
closes early on a US holiday, there is no price to close at and a trade goes into the next day. **Type the account number in `InpAccount`**: the bots then trade on that account and no other, also if MT5 does not call it a demo
account. Without the number they only show signals there. With `InpNoHedge` a waiting gold order that neither bot placed stops the Trend bot from opening trades; the bots never delete such an order.

The firm's news rule is stricter than it first looked: [a stop that is hit within 5 minutes of high-impact news is a violation](https://help.fundyourfx.com/trading-rules-guide/if-my-stop-loss-is-triggered-automatically-within-5-minutes-of-a-high-impact-new)
and positions must be closed before (read 1 Jan 2027), while its general rules say trades may be held. The file follows the strict one: close 7 minutes before, trade again 6 minutes after. If the calendar cannot be read,
no new trades.

To run it beside the demo, install a second MT5 in another folder: each has its own files, charts and settings.

## Results

- The text on each chart shows won trades and total for each rule, and why the last trade closed.
- File > Open Data Folder > MQL5 > Files has `GoldScalpDipDemo_trades.csv` and `GoldScalpSl1Demo_trades.csv`: one line for each closed trade with its rule, prices, result, note at entry,
  close reason, seconds held, and whether it closed before the minimum duration. They open in Numbers or Excel.
- MT5's own report: Toolbox > History, right click, Report.

## The rules

- **Dip bot:** a 5m candle closes 1.17 ATR from its 7-candle average. With the 30m and 1h trend it is a Trend trade, otherwise an Other trade, taken only if that rule is on. 03:00-12:00 New York, five trades a day
  for each rule. No fixed target: in profit it closes when movement is weak. Stop 2.5 x ATR(200), moved to the entry plus costs once the profit is as big as the stop. Closed at 16:30
  New York. The note keeps the signs seen: `sweep`, `choch`, `line` or `none`. The clock line on the chart must show the right New York time, otherwise change `InpServerAhead`.
- **Sl1 bot:** the same signal on 15m, any time of day. D = 2.5 x ATR(200), fixed when the signal candle closes. A limit order waits at SL1 (1 D), the stop is at 2.1 D, just beyond SL2,
  and profit is taken at TP2. The order is cancelled if TP1 comes first.
  While ADX(14) is 25 or more (Uday chose 25 over 22, `docs/sl1_filter_analysis.md`) and the DI lines point against the trade in the last finished candle, no order waits; if price touches SL1 then, the signal is dropped. Set `InpUseDi` to
  false for the plain rule (about 5 trades a week, `docs/sl1_filter_test_results.md`). With AUTO off, the bot shows each signal once and does not follow it. Order and trade end after five trading days, so a trade can stay open overnight and over a weekend. The note says
  whether the 30m and 1h trend was with or against it.
- The day ends at +3%.

Tested in the simulated MT5 (`tests/test_mt5_dip.py`, `tests/test_mt5_sl1.py`, and `tests/test_mt5_limits.py` for the limits and the minimum duration). On real prices without costs from four half-years, the Trend rule matched all 756 Python trades, and the SL1
rule 265 of 276; with the cost limit 165 of 165 and 148 of 152; the Other rule was checked on made-up prices only. v1.20 compiled in MetaEditor on 30 Dec 2026, v1.30 not yet.
