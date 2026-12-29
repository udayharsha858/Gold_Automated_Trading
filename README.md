# Gold Automated Trading

First draft of a gold (XAUUSD) strategy with a backtester. It connects to no broker and places no orders.

- `goldbot/strategy.py`: Asian-range breakout in the direction of the daily trend
- `goldbot/risk.py`: position size, daily loss limit, full stop on drawdown
- `goldbot/backtest.py`: simulation with spread, slippage and gaps
- `goldbot/config.py`: every setting

```
pip install -r requirements.txt
python -m pytest -q
python -m goldbot.data      # after putting HistData XAUUSD 1-minute zips in data/raw
python -m goldbot.report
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
