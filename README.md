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
