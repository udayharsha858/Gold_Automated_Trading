"""What a daily profit cap does. python -m goldbot.profit_cap"""
from concurrent.futures import ProcessPoolExecutor

import pandas as pd

from .backtest import summary
from .config import RiskConfig
from .data import load
from .scalping import IDEAS, TIMEFRAMES, prepare, score_days, simulate
from .trend import curve_stats, run_trend


def scalping(name: str) -> list[dict]:
    bars = load()
    d = prepare(bars, TIMEFRAMES[name])
    rows = []
    for idea in IDEAS:
        t = simulate(bars, d, TIMEFRAMES[name], idea)
        t = t[t.entry_time >= "2009-08-01"]
        off, on = score_days(t, 0), score_days(t, 0.03)
        rows.append({"rules": idea, "tf": name, "days": on["days"], "days_at_3%": on["capped"], "pf_off": round(off["pf"], 2),
                     "pf_on": round(on["pf"], 2), "return_off": round(off["return"], 1), "return_on": round(on["return"], 1),
                     "dd_off": round(off["max_dd"], 1), "dd_on": round(on["max_dd"], 1)})
    return rows


def trend(timeframe: str) -> list[dict]:
    bars, row = load(), {"rules": "trend", "tf": timeframe}
    for label, cap in (("off", 0.0), ("on", 0.03)):
        risk = RiskConfig(daily_profit_cap=cap)
        trades, equity, rm = run_trend(bars, risk=risk, trade_from="2009-08-01", timeframe=timeframe)
        daily = equity.groupby(equity.index.normalize()).last()
        c = curve_stats(daily, risk.starting_equity)
        row.update({"days": len(daily), "days_at_3%": rm.capped_days, f"pf_{label}": summary(trades, 1e4)["profit_factor"],
                    f"return_{label}": c["return_pct"], f"dd_{label}": c["max_dd_pct"], f"best_day_{label}": round(daily.pct_change().max() * 100, 2)})
    return [row]


def main() -> None:
    with ProcessPoolExecutor() as pool:
        a = [pool.submit(scalping, n) for n in TIMEFRAMES]
        b = [pool.submit(trend, t) for t in ("1h", "4h", "1D")]
        print(pd.DataFrame(sum((x.result() for x in a), [])).to_string(index=False), "\n")
        print(pd.DataFrame(sum((x.result() for x in b), [])).to_string(index=False))


if __name__ == "__main__":
    main()
