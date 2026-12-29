# Gold Automated Trading

First draft of a gold (XAUUSD) strategy with a backtester. It connects to no broker and places no orders.

- `goldbot/strategy.py`: Asian-range breakout in the direction of the daily trend
- `goldbot/risk.py`: position size, daily loss limit, full stop on drawdown
- `goldbot/backtest.py`: simulation with spread, slippage and gaps
- `goldbot/config.py`: every setting

```
pip install -r requirements.txt
python -m pytest -q
python -m goldbot.data 2021-01-01 2026-12-24   # downloads prices from Dukascopy
python -m goldbot.report
```

Settings are starting guesses. Never commit broker keys: this repository is public.
