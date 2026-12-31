# Gold Automated Trading

Gold (XAUUSD) strategies with a backtester, TradingView scripts (`tradingview/`) and an MT5 demo bot (`mt5/`). Nothing here can trade a real account.

- `goldbot/strategy.py`: Asian-range breakout in the direction of the daily trend
- `goldbot/risk.py`: position size, daily loss limit, full stop on drawdown
- `goldbot/backtest.py`: simulation with spread, slippage and gaps
- `goldbot/config.py`: every setting

```
pip install -r requirements.txt
python -m pytest -q
python -m goldbot.data      # after putting HistData XAUUSD 1-minute zips in data/raw
python -m goldbot.report
python -m goldbot.timeframes # the trend rules on 5m to 1D bars
python -m goldbot.scalping   # 18 scalping tests, see docs/scalping_test_results.md
python -m goldbot.profit_cap # the 3% daily cap, see docs/daily_profit_cap.md
python -m goldbot.points     # stop 10 / target 15 scalping rules, see docs/points_test_results.md
python -m goldbot.movement   # hold only while the move continues, see docs/movement_test_results.md
python -m goldbot.scalp_v2   # second scalping round, see docs/scalp_v2_test_results.md
python -m goldbot.confluence # features from Uday's chart, see docs/confluence_test_results.md
python -m goldbot.eq_pullback data/volume.csv.gz # equal highs and lows, CHoCH, Fibonacci pullback, see docs/eq_pullback_test_results.md
python -m goldbot.trend     # trend following against the breakout draft
```

Settings are starting guesses. Never commit broker keys: this repository is public.

## First backtest (HistData XAUUSD, April 2021 to 13 November 2026)

Default settings, 0.5% risk, $0.30 spread and $0.10 slippage per fill, drawdown stop switched off:

| Period | Trades | Win rate | Profit factor | Return | Max drawdown |
|---|---|---|---|---|---|
| Before 2026 | 532 | 43.6% | 1.03 | +4.1% | 13.3% |
| 2026 | 86 | 46.5% | 1.36 | +7.1% | 4.3% |
| Before 2026, double costs | 532 | 42.3% | 0.94 | -7.1% | 19.0% |

Neither period is statistically distinguishable from zero. With the 10% drawdown stop on, the bot
halts in December 2021. This version is not ready for real money.

## Trend following against the breakout draft

`goldbot/trend.py` holds trades for days or weeks. Normal costs plus a guessed yearly financing charge
(6% long, 1% short). 2009-2020 was not looked at until both sets of rules were written.

| Period | Version | Trades | Profit factor | Return | Max drawdown |
|---|---|---|---|---|---|
| 2009-2020 | Trend | 92 | 1.18 | +3.4% | 4.2% |
| 2009-2020 | Breakout | 1213 | 0.89 | -27.1% | 27.9% |
| 2021-2025 | Trend | 43 | 1.15 | +1.3% | 3.5% |
| 2021-2025 | Breakout | 569 | 1.09 | +11.6% | 13.3% |
| 2026 | Trend | 6 | 4.43 | +1.4% | 1.4% |
| 2026 | Breakout | 86 | 1.36 | +7.1% | 4.3% |

With doubled costs the trend version loses slightly in 2009-2020 and 2021-2025. No trend result is
statistically distinguishable from zero. This section starts 2021 in January, the one above in April.

## The trend rules on other timeframes

`goldbot/timeframes.py`, same settings counted in bars of that size. Return after normal costs (profit factor):

| Timeframe | Trades a year | 2009-2020 | 2021-2025 | 2026 | 2009-2020 with double costs |
|---|---|---|---|---|---|
| 5m | 2137 | -100% (0.56) | -100% (0.63) | -12.2% (0.97) | -100% |
| 15m | 783 | -97.1% (0.81) | -66.8% (0.85) | +10.0% (1.07) | -100% |
| 30m | 404 | -55.6% (0.91) | -22.5% (0.93) | +14.5% (1.20) | -93.7% |
| 1h | 188 | +39.3% (1.07) | +2.1% (1.01) | +9.2% (1.22) | -36.4% |
| 4h | 48 | +10.6% (1.09) | +12.3% (1.28) | +4.4% (1.65) | -7.3% |
| 1D | 8 | +3.4% (1.18) | +1.3% (1.15) | +1.4% (4.43) | -1.6% |

4h is the best balance so far, but it was picked after seeing these results, and no after-cost result here is
statistically distinguishable from zero on the profitable side.
