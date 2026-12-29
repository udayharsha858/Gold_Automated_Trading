"""Test the scalping ideas in docs/scalping_test_plan.md. python -m goldbot.scalping

Times are "server" time: New York plus 7 hours, so 10 means 03:00 New York.
"""
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from .config import StrategyConfig
from .data import load
from .strategy import trend_series
from .trend import signal_bars

RISK, MAX_LEVERAGE = 0.005, 10.0
PERIODS = {"choose 2009-2018": ("2009-08-01", "2019-01-01"), "check 2019-2026": ("2019-01-01", "2027-01-01")}
TIMEFRAMES = {"5m": "5min", "15m": "15min", "30m": "30min"}


def prepare(bars: pd.DataFrame, timeframe: str) -> pd.DataFrame:
    """Signal bars with everything known at each bar's close."""
    d, _ = signal_bars(bars, timeframe)
    size = pd.Timedelta(timeframe)
    prev = d.close.shift()
    d["atr"] = pd.concat([d.high - d.low, (d.high - prev).abs(), (d.low - prev).abs()], axis=1).max(axis=1).rolling(20).mean()
    d["sma"], d["sd"] = d.close.rolling(20).mean(), d.close.rolling(20).std(ddof=0)
    move = d.close.diff()
    gain = move.clip(lower=0).ewm(alpha=0.5, adjust=False).mean()
    loss = (-move.clip(upper=0)).ewm(alpha=0.5, adjust=False).mean()
    d["rsi2"] = 100 * gain / (gain + loss)
    d["top"], d["bottom"] = d.high.rolling(20).max().shift(), d.low.rolling(20).min().shift()
    d["day"] = d.index.normalize()
    d["ends"] = d.index + size
    d["minute"] = ((d.ends - d.day).dt.total_seconds() / 60).astype(int)   # minute of the day at the bar's close

    h4, _ = signal_bars(bars, "4h")
    trend = pd.DataFrame({"known": h4.index + pd.Timedelta("4h"), "trend": trend_series(h4.close, StrategyConfig())})
    d["trend"] = pd.merge_asof(d[["ends"]].reset_index(drop=True), trend, left_on="ends", right_on="known").trend.fillna(0).to_numpy()
    days = d.groupby("day").agg(high=("high", "max"), low=("low", "min")).shift()
    d["y_high"], d["y_low"] = d.day.map(days.high), d.day.map(days.low)
    return d


def first_per_day(d: pd.DataFrame, mask: pd.Series) -> pd.Series:
    return mask & (mask.groupby(d.day).cumsum() == 1)


def between(d: pd.DataFrame, start_hour: float, end_hour: float) -> pd.Series:
    return (d.minute > start_hour * 60) & (d.minute <= end_hour * 60)


def signals(d: pd.DataFrame, idea: str) -> tuple[pd.DataFrame, int, int]:
    """Rows: bar number, side, stop and target as prices, or as distances from the entry. Plus max bars, flat minute."""
    c, a, side = d.close, d.atr, pd.Series(0, index=d.index)
    stop_d = target_d = stop_p = target_p = pd.Series(np.nan, index=d.index)
    max_bars, flat = 10 ** 6, 23 * 60
    if idea == "asia_fade":
        ok = between(d, 2, 9)
        side = side.mask(ok & (c < d.sma - 2 * d.sd), 1).mask(ok & (c > d.sma + 2 * d.sd), -1)
        stop_d, target_p, max_bars, flat = 2 * a, d.sma, 24, 10 * 60
    elif idea == "trend_pullback":
        ok = between(d, 10, 23)
        side = side.mask(ok & (d.trend == 1) & (d.rsi2 < 10), 1).mask(ok & (d.trend == -1) & (d.rsi2 > 90), -1)
        stop_d, target_d, max_bars, flat = 2 * a, 1.5 * a, 24, 23 * 60 + 30
    elif idea == "ny_range":
        inside = d[between(d, 15, 16)].groupby("day").agg(high=("high", "max"), low=("low", "min"))
        top, bottom = d.day.map(inside.high), d.day.map(inside.low)
        out = first_per_day(d, between(d, 16, 19) & ((c > top) | (c < bottom)))
        side = side.mask(out & (c > top) & (d.trend == 1), 1).mask(out & (c < bottom) & (d.trend == -1), -1)
        stop_p = bottom.where(side == 1, top)
        target_d = 2 * (c - stop_p).abs()
    elif idea == "momentum":
        ok = between(d, 10, 19)
        side = side.mask(ok & (d.trend == 1) & (c > d.top), 1).mask(ok & (d.trend == -1) & (c < d.bottom), -1)
        stop_d, target_d = 1.5 * a, 3 * a
    elif idea == "spike_fade":
        size = d.high - d.low
        ok = between(d, 10, 23) & (size > 3 * a.shift())
        side = side.mask(ok & (c <= d.low + size / 4), 1).mask(ok & (c >= d.high - size / 4), -1)
        stop_d, target_d, max_bars, flat = size / 2, size / 2, 12, 23 * 60 + 30
    elif idea == "day_level_sweep":
        ok = between(d, 10, 23)
        up = first_per_day(d, ok & (d.high > d.y_high) & (c < d.y_high))
        down = first_per_day(d, ok & (d.low < d.y_low) & (c > d.y_low))
        side = side.mask(down, 1).mask(up & ~down, -1)
        stop_p = (d.low - a / 4).where(side == 1, d.high + a / 4)
        target_d = 2 * (c - stop_p).abs()
    else:
        raise ValueError(idea)
    out = pd.DataFrame({"bar": np.arange(len(d)), "side": side, "stop_d": stop_d, "target_d": target_d, "stop_p": stop_p,
                        "target_p": target_p, "ends": d.ends, "atr": a})
    return out[(out.side != 0) & out.atr.notna()], max_bars, flat


IDEAS = ("asia_fade", "trend_pullback", "ny_range", "momentum", "spike_fade", "day_level_sweep")


def simulate(bars: pd.DataFrame, d: pd.DataFrame, timeframe: str, idea: str) -> pd.DataFrame:
    """One trade at a time, followed on 5-minute bars. The stop is assumed first when a bar touches both."""
    sig, max_bars, flat = signals(d, idea)
    server = (bars.index.tz_convert("America/New_York").tz_localize(None) + pd.Timedelta(hours=7)).as_unit("s")
    t = server.asi8
    o, h, l, c = (bars[x].to_numpy() for x in ("open", "high", "low", "close"))
    ends = pd.DatetimeIndex(sig.ends).as_unit("s").asi8
    starts = np.searchsorted(t, ends)
    limit = pd.Timedelta(timeframe).total_seconds() * max_bars
    free, rows = 0, []
    for k, (j, side, sd, td, sp, tp) in enumerate(zip(starts, sig.side, sig.stop_d, sig.target_d, sig.stop_p, sig.target_p)):
        if j < free or j >= len(t) or t[j] - ends[k] > 1800:     # still in a trade, or the market closed
            continue
        entry = o[j]
        stop = entry - side * sd if np.isnan(sp) else sp
        target = entry + side * td if np.isnan(tp) else tp
        risk = (entry - stop) * side
        close_at = t[j] // 86400 * 86400 + flat * 60
        if risk <= 0 or (target - entry) * side <= 0 or t[j] >= close_at:
            continue
        i, end, best = j, min(close_at, t[j] + limit), 0.0     # best: furthest profit before the exit bar
        while True:
            if ((l[i] if side == 1 else h[i]) - stop) * side <= 0:
                exit_, limit_fill = (min(o[i], stop) if side == 1 else max(o[i], stop)), False
                break
            if ((h[i] if side == 1 else l[i]) - target) * side >= 0:
                exit_, limit_fill = target, True
                break
            if i + 1 >= len(t) or t[i + 1] >= end:
                exit_, limit_fill = c[i], False
                break
            best = max(best, (h[i] if side == 1 else l[i]) * side - entry * side)
            i += 1
        free = i + 1
        rows.append((bars.index[j], bars.index[i], side, entry, exit_, risk, limit_fill, best))
    return pd.DataFrame(rows, columns=["entry_time", "exit_time", "side", "entry", "exit", "risk", "limit_fill", "best"])


def score(trades: pd.DataFrame, factor: float) -> dict:
    cost = factor * (0.30 + 0.10 * np.where(trades.limit_fill, 1, 2))
    risk = trades.risk + factor * 0.50
    share = np.minimum(RISK, MAX_LEVERAGE * risk / trades.entry)       # part of the account at risk
    r = ((trades.exit - trades.entry) * trades.side - cost) / risk
    result = share * r
    equity = np.concatenate([[1.0], np.cumprod(1 + result)])
    return {"pf": round(result[result > 0].sum() / -result[result < 0].sum(), 2), "avg_r": round(r.mean(), 3),
            "t": round(r.mean() / r.std() * len(r) ** 0.5, 1), "return": round((equity[-1] - 1) * 100, 1),
            "max_dd": round((1 - equity / np.maximum.accumulate(equity)).max() * 100, 1)}


def score_days(trades: pd.DataFrame, cap: float, loss: float = 0.02, factor: float = 1) -> dict:
    """Play the trades day by day: stop for the day after `loss`, and close everything at +`cap` (0 is off)."""
    day = (trades.entry_time.dt.tz_convert("America/New_York").dt.tz_localize(None) + pd.Timedelta(hours=7)).dt.normalize()
    equity = peak = 1.0
    worst, results, capped, days = 0.0, [], 0, 0
    today, start, done = None, 1.0, False
    for d, side, entry, exit_, risk, limit_fill, best in zip(day, trades.side, trades.entry, trades.exit, trades.risk,
                                                             trades.limit_fill, trades.best):
        if d != today:
            today, start, done, days = d, equity, False, days + 1
        if done:
            continue
        full = risk + factor * 0.50
        ounces = equity * min(RISK / full, MAX_LEVERAGE / entry)
        cost = factor * (0.30 + 0.10 * (1 if limit_fill else 2))
        move = (exit_ - entry) * side
        if cap:      # profit per ounce, before costs, that brings the day to the cap; closed at market
            need = (start * (1 + cap) - equity) / ounces + factor * 0.50
            reach = max(best, move) if limit_fill else best
            if need <= reach:
                move, cost, done = need, factor * 0.50, True
        gained = (move - cost) * ounces / equity
        equity *= 1 + gained
        results.append(gained)
        peak = max(peak, equity)
        worst = max(worst, 1 - equity / peak)
        if cap and equity >= start * (1 + cap) * (1 - 1e-12):
            done = True
        capped += done
        if equity <= start * (1 - loss):
            done = True
    r = np.array(results)
    return {"days": days, "capped": capped, "pf": r[r > 0].sum() / -r[r < 0].sum(), "return": (equity - 1) * 100, "max_dd": worst * 100}


def test(name: str) -> list[dict]:
    bars = load()
    d = prepare(bars, TIMEFRAMES[name])
    rows = []
    for idea in IDEAS:
        trades = simulate(bars, d, TIMEFRAMES[name], idea)
        for period, (a, b) in PERIODS.items():
            x = trades[(trades.entry_time >= pd.Timestamp(a, tz="UTC")) & (trades.entry_time < pd.Timestamp(b, tz="UTC"))]
            row = {"idea": idea, "tf": name, "period": period, "trades": len(x), "win%": None}
            for label, factor in (("free", 0), ("normal", 1), ("double", 2)):
                row.update({f"{label}_{k}": v for k, v in score(x, factor).items() if label != "free" or k in ("pf", "t")})
            row["win%"] = round((((x.exit - x.entry) * x.side - 0.5) > 0).mean() * 100, 1)
            need_t = 2.8 if period.startswith("choose") else 1.7
            row["passes"] = bool(row["normal_pf"] >= 1.10 and row["double_pf"] > 1.0 and row["normal_t"] >= need_t and len(x) >= 300)
            rows.append(row)
    return rows


def main() -> None:
    with ProcessPoolExecutor() as pool:
        table = pd.DataFrame(sum(pool.map(test, TIMEFRAMES), []))
    pd.set_option("display.width", 250)
    for period in PERIODS:
        print(f"\n{period}")
        print(table[table.period == period].drop(columns="period").sort_values(["idea", "tf"]).to_string(index=False))
    if len(sys.argv) > 1:
        table.to_csv(sys.argv[1], index=False)


if __name__ == "__main__":
    main()
