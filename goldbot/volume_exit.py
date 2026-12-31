"""Test the exits in docs/volume_exit_test_plan.md. python -m goldbot.volume_exit data/ticks [GC.json]"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from . import levels_filter as sl1, luxlayout as lux
from .confluence import COVER, results
from .data import load
from .levels import NONE, first, setups
from .points import load_m1
from .spread_stop import cheap
from .volume import SPANS, load_ticks, relative, spans, summary

READINGS = ("climax", "fading", "delta", "vwap", "profile")


def profile(price: np.ndarray, volume: np.ndarray, steps: int = 50, share: float = 0.7) -> tuple[float, float, float]:
    """Value area low, point of control and value area high."""
    edges = np.linspace(price.min(), price.max() + 1e-9, steps + 1)
    v = np.histogram(price, edges, weights=volume)[0]
    a = b = int(v.argmax())
    while v[a:b + 1].sum() < share * v.sum():
        up, down = v[b + 1] if b + 1 < steps else -1, v[a - 1] if a else -1
        a, b = (a, b + 1) if up >= down else (a - 1, b)
    top = int(v.argmax())
    return edges[a], (edges[top] + edges[top + 1]) / 2, edges[b + 1]


def readings(m: dict, d: pd.DataFrame, ticks: pd.Series, seconds: int) -> dict:
    """For each side of a trade (+1 a buy) and reading: does the finished candle say "close"?"""
    t, o, h, l, c = (m[k] for k in ("t", "open", "high", "low", "close"))
    v = ticks.reindex(pd.to_datetime(t, unit="s")).fillna(0).to_numpy(float)
    day, typical = t // 86400, (h + l + c) / 3
    new = np.r_[True, day[1:] != day[:-1]]
    began, start = np.flatnonzero(new), np.flatnonzero(new)[np.cumsum(new) - 1]
    sums = lambda x: np.r_[0, np.cumsum(x)]
    volume, money, signed = sums(v), sums(v * typical), sums(v * np.sign(c - o))
    after = np.searchsorted(t, d.end.to_numpy())                         # first minute after the candle
    last = np.maximum(after - 1, 0)
    a = start[last]
    with np.errstate(invalid="ignore", divide="ignore"):
        vwap = (money[after] - money[a]) / (volume[after] - volume[a])
    hour = signed[after] - signed[np.searchsorted(t, d.end.to_numpy() - 3600)]
    rv = relative(ticks, d.index, seconds).rv
    mean = rv.rolling(3600 // seconds).mean().to_numpy()
    size = np.diff(np.r_[began, len(t)])
    areas, known = {}, None
    for b, n in zip(began, size):
        areas[day[b]] = known
        if n > 300 and v[b:b + n].sum() > 0:
            known = profile(typical[b:b + n], v[b:b + n])
    levels = np.array([areas.get(x) or (np.nan,) * 3 for x in day[last]])
    close, D = d.close.to_numpy(), d.R.to_numpy()
    out = {}
    for s in (1, -1):
        far = (d.high.rolling(3).max() if s == 1 else d.low.rolling(3).min()).to_numpy()
        turned = ((far[:, None] - levels) * s >= -0.1 * D[:, None]) & ((close[:, None] - levels) * s < 0)
        out[s] = {"climax": rv.to_numpy() > 1.5, "fading": mean < 1.0, "delta": hour * s < 0, "vwap": (close - vwap) * s < 0, "profile": turned.any(axis=1)}
    return out


def moments(m: dict, a: dict, s: int, at: int, x: int, p: float, R: float) -> np.ndarray:
    """SL1: the candles inside the trade at which price turns after at least 1 R of profit."""
    k = np.arange(np.searchsorted(a["starts"], at + 2), np.searchsorted(a["starts"], x + 1))
    if not len(k):
        return k
    best = np.maximum.accumulate((m["high" if s == 1 else "low"][at + 1:x + 1] - p) * s)
    end = a["starts"][k] - 1
    ok = (best[end - at - 1] >= R) & ((a["close"][k] - p) * s > COVER) & ((a["close"][k] - a["low" if s == 1 else "high"][k - 1]) * s < 0) & (end < x)
    return k[ok]


def closed(m: dict, row: tuple, at: int, x: int, price: float, why: str) -> tuple:
    return row[0], m["utc"][x], *row[2:5], price, row[6], False, row[8], why, int(m["t"][x] - m["t"][at]), row[11]


def sl1_trades(m: dict, d: pd.DataFrame, a: dict, says: dict, version: str) -> pd.DataFrame:
    """`version`: now, breakeven, turn (every moment) or one of the readings. The column k is the first decision moment."""
    free, rows = 0, []
    for i, s, j, last in setups(m, d, "lux", True):
        if j < free:
            continue
        free, row = sl1.one(m, a, i, s, j, last, "di", "tp2")
        if not row:
            continue
        at, x = (int(np.searchsorted(m["utc"], v)) for v in row[:2])
        p, R = row[4], row[6]
        k = moments(m, a, s, at, x, p, R)
        mark = int(k[0]) if len(k) else -1
        if version == "breakeven":
            good, bad = (m["high"], m["low"]) if s == 1 else (m["low"], m["high"])
            goal = first((good[at + 1:x + 1] - a["close"][i]) * s >= a["R"][i])
            if goal < NONE:
                g, safe = at + 1 + goal, p + s * COVER
                back = first((bad[g + 1:x + 1] - safe) * s <= 0)
                if back < NONE:
                    b = g + 1 + back
                    row, free = closed(m, row, at, b, (min if s == 1 else max)(m["open"][b], safe), "stop at entry"), b + 1
        elif version != "now":
            k = k if version == "turn" else k[says[s][version][k]]
            if len(k):
                e = int(a["starts"][k[0]]) - 1
                row, free = closed(m, row, at, e, m["close"][e], "closed in the middle"), e + 1
        rows.append((*row, mark))
    return pd.DataFrame(rows, columns=sl1.COLUMNS + ["k"])


def add(x: pd.DataFrame) -> pd.DataFrame:
    x["r"], x["when"] = results(x, "bright")[0], pd.to_datetime(x.entry_time, unit="s")
    return x


def choices(m: dict, d: pd.DataFrame, a: dict, says: dict, bot: str) -> pd.DataFrame:
    """The first decision moment of each trade: result of closing there and of holding."""
    if bot == "SL1":
        now = sl1_trades(m, d, a, says, "now")
        now = now[now.k >= 0].reset_index(drop=True)
        cut = now.assign(exit=m["close"][a["starts"][now.k] - 1], limit_out=False)
        out = pd.DataFrame({"when": pd.to_datetime(now.entry_time, unit="s"), "side": now.side, "k": now.k, "hold": results(now, "bright")[0], "close": results(cut, "bright")[0]})
    else:
        free, rows, index = 0, [], []
        never = {**a, "ok": {s: np.zeros(len(d), bool) for s in (1, -1)}}
        for i, s, j, last in lux.signals(m, d, "dip"):
            if j < free:
                continue
            x, row = lux.follow_trade(m, a, i, s, j, last, "move")
            free = x + 1
            if row[9] == "movement weak":
                rows.append((row, lux.follow_trade(m, never, i, s, j, last, "move")[1]))
                index.append(int(np.searchsorted(a["starts"], x + 1)))
        cut, hold = (pd.DataFrame([r[n] for r in rows], columns=lux.COLUMNS) for n in (0, 1))
        out = pd.DataFrame({"when": pd.to_datetime(cut.entry_time, unit="s"), "side": cut.side, "k": index, "hold": results(hold, "bright")[0], "close": results(cut, "bright")[0]})
    for name in READINGS:
        out[name] = [bool(says[s][name][k]) for s, k in zip(out.side, out.k)]
    return out


def versus(x: pd.DataFrame, yes: pd.Series) -> dict:
    """Hold minus close where the reading says close and where it says hold; t of the difference between them."""
    gain = x.hold - x.close
    a, b = gain[yes], gain[~yes]
    out = {"says close": len(a), "says hold": len(b)}
    if min(len(a), len(b)) < 5:
        return out
    return out | {"close there": round(x.close[yes].mean(), 2), "hold there": round(x.hold[yes].mean(), 2), "close else": round(x.close[~yes].mean(), 2),
                  "hold else": round(x.hold[~yes].mean(), 2), "t": round((b.mean() - a.mean()) / (a.var() / len(a) + b.var() / len(b)) ** 0.5, 2)}


def work(bot: str) -> str:
    m, bars, ticks = load_m1(), load(), load_ticks(sys.argv[1])
    seconds = 300 if bot == "Trend" else 900
    d = lux.features(bars, seconds)
    d = d if bot == "Trend" else sl1.lines(d, level=25)
    says = readings(m, d, ticks, seconds)
    # sl1.one needs its own arrays; the exits also need the candles' lows, highs and first minutes after the close
    a = lux.arrays(m, d) if bot == "Trend" else {**sl1.arrays(d), "low": d.low.to_numpy(), "high": d.high.to_numpy(), "starts": np.searchsorted(m["t"], d.end)}
    signal, distance = ("dip", d.R) if bot == "Trend" else ("lux", (sl1.STOP - 1) * d.R)
    e, text, rows = cheap(d, signal, distance), [], []
    if bot == "Trend":
        oks = {"now": None, "never close early": {s: np.zeros(len(d), bool) for s in (1, -1)}, **{n: {s: says[s][n] for s in (1, -1)} for n in READINGS}}
        done = {n: trend_trades(m, e, a if ok is None else {**a, "ok": ok}) for n, ok in oks.items()}
        assert done["now"].drop(columns=["r", "when"]).equals(lux.simulate(m, e, "dip", "move"))
    else:
        done = {n: add(sl1_trades(m, e, a, says, n)) for n in ("now", "breakeven", "turn", *READINGS)}
        done["TP1"] = add(sl1.simulate(m, e, "di", "tp1"))
        assert done["now"][sl1.COLUMNS].equals(sl1.simulate(m, e, "di", "tp2"))
        rows_ = []
        for s, y in spans(done["now"]):                                      # how far did the trades that lost go first?
            lost = y[y.why == "stop beyond SL2"]
            far = lost.best / lost.R
            rows_.append({"span": s, "trades": len(y), "stop hit": len(lost), **{f"lost after +{v} R": int((far >= v).sum()) for v in (0.5, 1, 1.5)},
                          "TP2": int((y.why == "TP2").sum()), "reached +1 R": int((y.best >= y.R).sum()), "of these TP2": int(((y.best >= y.R) & (y.why == "TP2")).sum())})
        text.append("HOW FAR SL1 TRADES GO\n" + pd.DataFrame(rows_).to_string(index=False))
    for n, x in done.items():
        rows += [{"version": n, "span": s, **summary(y), "avg win": round(y.r[y.r > 0].mean(), 2)} for s, y in spans(x)]
    text.append("VERSIONS\n" + pd.DataFrame(rows).to_string(index=False))
    text.append("CLOSED EARLY\n" + pd.Series({n: int((x.why == ("movement weak" if bot == "Trend" else "closed in the middle")).sum()) for n, x in done.items()}).to_string())
    for name, z in (("with the cost limit", e), ("ALL SIGNALS, no cost limit", d)):
        x = choices(m, z, a, says, bot)
        rows = [{"span": s, "moments": len(y), "close": round(y.close.mean(), 3), "hold": round(y.hold.mean(), 3), "t hold-close": round((y.hold - y.close).mean() / (y.hold - y.close).std() * len(y) ** 0.5, 2)} for s, y in spans(x) if len(y) > 5]
        text.append(f"FIRST DECISION MOMENT, {name}\n" + pd.DataFrame(rows).to_string(index=False))
        text.append(pd.DataFrame([{"reading": n, "span": s, **versus(y, y[n])} for n in READINGS for s, y in spans(x)]).to_string(index=False))
        if bot == "SL1" and len(sys.argv) > 2:
            f = futures(sys.argv[2])
            at = d.end.to_numpy()[x.k]
            i = np.searchsorted(f.index.as_unit("s").asi8 + 3600, at, side="right") - 1
            fresh = (i >= 0) & (at - (f.index.as_unit("s").asi8[i] + 3600) < 3600) & f.rv.notna().to_numpy()[i]
            y = x[fresh]
            text.append("COMEX, last finished hour: " + str(versus(y, pd.Series(f.rv.to_numpy()[i][fresh] > 1.5, index=y.index))) + f" from {y.when.min()}")
    return f"\n===== {bot} =====\n" + "\n\n".join(text)


def futures(path: str) -> pd.DataFrame:
    x = json.load(open(path))["chart"]["result"][0]
    v = pd.Series(x["indicators"]["quote"][0]["volume"], index=pd.to_datetime(x["timestamp"], unit="s", utc=True), dtype=float).dropna()
    v.index = v.index.tz_convert("America/New_York").tz_localize(None) + pd.Timedelta(hours=7)
    v = v[(v > 0) & (v.index.minute == 0)]
    return pd.DataFrame({"v": v, "rv": v / v.groupby(v.index.hour).transform(lambda x: x.rolling(20, min_periods=10).mean().shift())})


def trend_trades(m: dict, d: pd.DataFrame, a: dict) -> pd.DataFrame:
    """lux.simulate with prepared arrays."""
    free, today, count, rows = 0, None, 0, []
    for i, s, j, last in lux.signals(m, d, "dip"):
        if a["day"][i] != today:
            today, count = a["day"][i], 0
        if j < free or count >= lux.PER_DAY:
            continue
        x, row = lux.follow_trade(m, a, i, s, j, last, "move")
        rows.append(row)
        count, free = count + 1, x + 1
    return add(pd.DataFrame(rows, columns=lux.COLUMNS))


if __name__ == "__main__":
    pd.set_option("display.width", 250, "display.max_columns", 40, "display.max_rows", 500)
    with ProcessPoolExecutor(2) as pool:
        for out in pool.map(work, ("SL1", "Trend")):
            print(out)
