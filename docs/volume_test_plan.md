# Test plan: tick volume at the signal

Written and committed before the run. Uday (31 Dec 2026) asked whether the bots check volume when they take a signal, and to test it. They do not.

**Data.** Spot gold has no single market volume. The HistData 1-minute files have a volume column that is always 0, so tick volume is counted from HistData's tick files: the number of
quotes in each candle, 2009 to 13 November 2026. MT5's tick volume is the same kind of count, from the broker's own feed.

**Relative volume (RV)** = quotes in the candle / average quotes in the candles of the same clock time on the 20 trading days before. This takes out the daily rhythm and slow changes of
the feed. Only finished candles are used.

**Base:** both demo rules as in v1.30: Trend (5m `dip` + `move`) and SL1 (15m, ADX 25 and DI filter, TP2), 8% cost limit, BrightFunded costs, 0.5% risk without compounding.

| Version | Rule | Idea |
|---|---|---|
| skip high | no trade if RV is over 1.5 | heavy selling in the dip goes on |
| only high | trade only if RV is over 1.5 | heavy volume is the end of the selling |
| skip low | no trade if RV is under 1.0 | a signal needs normal volume behind it |

Volume is read at the signal candle in both bots. For SL1, whose order fills later, the three versions are also tested with the last finished candle before price touches SL1.
That is 3 x 3 = 9 new tries, about 371 in all on these prices.

**Reported:** trades, wins, profit factor, total and deepest fall by period, each bot alone and, for the volume at the signal, both together with the rule "one trade at a time". Also the average result of the trades the
filter removes against those it keeps, with the t of the difference.

**Worth proposing** only if the profit factor is higher than now in both 2009-2018 and 2019-2026 and the removed trades are worse than the kept ones in both. After this many tries, a t
under about 3 is not evidence of a real improvement.

**For information only, not used to choose:** limits of 1.25 and 2.0; the result by thirds of RV; the same split on all signals without the 8% cost limit, which has more trades;
and how well this tick volume agrees with another feed and with COMEX gold futures, if they can be downloaded.
