import numpy as np
import pandas as pd

from goldbot.accounts import breaches, days, path, with_lots


def test_days_and_breaches():
    bars = pd.DataFrame({"open": 100.0, "high": 101.0, "low": 95.0, "close": [100.0, 98, 97, 104]},
                        index=pd.date_range("2024-01-02 12:00", periods=4, freq="5min", tz="UTC"))
    x = pd.DataFrame({"entry_time": [bars.index[0]], "exit_time": [bars.index[3]], "side": [1], "entry": [100.0], "exit": [104.0], "R": [10.0], "r": [0.4]})
    p = path(bars, x, 0.0)
    assert np.allclose(p.worst, [-0.5, -0.5, -0.5, -0.5]) and np.allclose(p.close, [0, -0.2, -0.3, 0.4])
    low, close = days(p, x.r.to_numpy(), 0.1, np.unique(p.day))
    assert np.allclose(low, [0.95]) and np.allclose(close, [1.04])


def test_which_limit_breaks_first():
    close = np.array([1.0, 1.04, 1.03, 1.01, 0.99, 0.97])
    low = close - 0.001
    at = np.array([0])
    assert breaches(low, close, at, 0.05, 0.06, True).tolist() == [2]       # 7% below the highest point
    assert breaches(low, close, at, 0.05, 0.06, False).tolist() == [0]      # but only 3% below the start
    assert breaches(low, close, at, 0.015, 0.06, True).tolist() == [1]


def test_whole_lots():
    x = pd.DataFrame({"R": [24.5, 24.5], "r": [-1.0, 1.0]})
    share, size = with_lots(x, 0.5, 500, 0.005, True)
    assert size.tolist() == [1, 1] and np.allclose(share, [25 / 500, 25 / 475])
    assert with_lots(x, 0.5, 500, 0.005, False)[1].tolist() == [0, 0]
    assert with_lots(x, 0.5, 50000, 0.0025, False)[1].tolist() == [5, 4]
