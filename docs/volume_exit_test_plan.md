# Test plan: volume decides between closing in the middle and holding

Written and committed before the run. Uday (31 Dec 2026): a trade is open and its target is far. When price starts to turn on the way, can volume say whether to close in the middle or hold on?
They want the different ways of reading volume tried, not just volume bars. Test only; the demo bots stay unchanged.

**Base:** the v1.30 demo rules, 8% cost limit, BrightFunded costs, 0.5% risk without compounding, March 2009 to 13 November 2026. Entries do not change.

- **SL1 (15m):** holds to TP2 (2.7 times the risk) or the stop, with nothing in between.
- **Trend (5m):** no target. Closes when movement is weak, and moves the stop to the entry plus $0.50 once the gain equals the risk.

**The moment of decision**, the same for every version of a bot, on finished candles only:

- SL1: the trade has been at least 1 R (its risk) in profit, and a 15m candle now closes beyond the previous candle's far end against the trade (for a buy, below its low), while the trade is still more than $0.50 up. Looked for again at each candle.
- Trend: the bot's own "movement is weak" signal.

| Reading of volume | Close if, at that moment (for a buy; sells mirror) |
|---|---|
| climax | the candle's relative volume (RV, see `volume_test_plan.md`) is over 1.5 |
| fading | the average RV of the last hour is under 1.0 |
| delta | the last hour's down volume is over its up volume. Volume of a 1-minute candle counts as up or down by its colour, as TradingView's volume delta does |
| VWAP | the close is below the day's volume weighted average price (day from 5 pm New York) |
| profile | in the last 3 candles price came within 0.1 D of yesterday's value area high, value area low or point of control, or crossed it, and closed below that level |

If the condition is not met the trade is held. D is 2.5 x ATR 200 (SL1: the distance from the signal to SL1). The value area holds 70% of the day's volume, on 50 price steps.

**Without volume, beside them:** SL1: now; close at TP1; stop to the entry plus $0.50 at TP1; close at every such moment. Trend: now (close at every such moment); never close at it.

New tries: SL1 5 + 2, Trend 5 + 1 = 13 (closing SL1 at TP1 was tested before).

**The main question** is answered directly: at the first decision moment of each trade, what does closing give, and what does holding to the bot's other exits give? The difference (hold minus close, in R) is compared between the moments
where a reading says "close" and where it says "hold". A useful reading has a clearly lower difference where it says "close". The same is done without the 8% cost limit, for more trades.

**Worth proposing** only if, in both 2009-2018 and 2019-2026, the version's profit factor is higher than the bot's now and higher than the best version without volume, and the
t of the difference above is at least 3. No limits will be tuned afterwards.

**What can't be tested honestly**

- Real institutional orders: spot gold trades between banks and brokers, and nobody publishes those orders. Order flow, footprint and order book depth need paid COMEX data.
- COMEX gold futures volume is real traded volume, but free 5m data covers only the last 60 days and hourly data starts in 2024. So for information only: on SL1 trades since then, the climax reading with the last finished hour's futures volume.
- COT reports (large funds' positions) come weekly, too slow for a trade of some hours.
- All readings above use HistData's tick volume. A broker's own counts differ.
