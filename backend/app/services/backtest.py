"""Walk-forward backtest of the forecaster.

For every `step` trading days in the history, the model is fitted using only
the data up to that day, and its forecast is compared with what the price
actually did over the horizon. Nothing from the future leaks into a forecast.
"""

import math

import numpy as np
import pandas as pd

from app.core.cache import ttl_cache
from app.services.predictor import (
    LOOKBACK_DAYS,
    TRADING_DAYS_PER_MONTH,
    fetch_historical_prices,
    forecast_from_history,
)

STEP_DAYS = 5          # one forecast per trading week
MIN_HISTORY = LOOKBACK_DAYS + 1
CONFIDENCE_BUCKETS = [(0.50, 0.55), (0.55, 0.60), (0.60, 0.65), (0.65, 1.01)]


def _pct(hits: int, n: int) -> float | None:
    return round(100 * hits / n, 1) if n else None


def backtest_history(ticker: str, df: pd.DataFrame, months: int, step: int = STEP_DAYS) -> dict | None:
    h = TRADING_DAYS_PER_MONTH * months
    closes = df["Close"].to_numpy(dtype=float)
    dates = df["Date"]
    if len(closes) < MIN_HISTORY + h + step:
        return None

    n = dir_hits = up_actual = in_range = 0
    abs_err = []
    signals = {s: {"n": 0, "hits": 0} for s in ("BUY", "SELL", "HOLD")}
    buckets = [{"n": 0, "hits": 0, "conf_sum": 0.0} for _ in CONFIDENCE_BUCKETS]
    first_date = last_date = None

    # Only the trailing window the model actually uses is passed in, for speed
    window = LOOKBACK_DAYS + 1
    for i in range(MIN_HISTORY - 1, len(closes) - h, step):
        f = forecast_from_history(ticker, df.iloc[i + 1 - window: i + 1], months)
        if f is None:
            continue
        now, later = closes[i], closes[i + h]
        actual_change = later / now - 1
        went_up = later > now

        n += 1
        up_actual += went_up
        dir_hits += (f["prob_up"] > 0.5) == went_up
        in_range += f["price_range"]["low"] <= later <= f["price_range"]["high"]
        abs_err.append(abs(later - f["predicted_price"]) / later)

        sig = f["signal"]
        s = signals[sig]
        s["n"] += 1
        if sig == "BUY":
            hit = went_up
        elif sig == "SELL":
            hit = not went_up
        else:
            hit = abs(math.log(later / now)) <= math.log(1 + f["hold_band_pct"] / 100)
        s["hits"] += hit

        if sig in ("BUY", "SELL"):
            for b, (lo, hi) in zip(buckets, CONFIDENCE_BUCKETS):
                if lo <= f["confidence"] < hi:
                    b["n"] += 1
                    b["hits"] += hit
                    b["conf_sum"] += f["confidence"]
                    break

        first_date = first_date or dates.iloc[i]
        last_date = dates.iloc[i]

    if n == 0:
        return None

    calls = signals["BUY"]["n"] + signals["SELL"]["n"]
    call_hits = signals["BUY"]["hits"] + signals["SELL"]["hits"]
    base_up = up_actual / n

    return {
        "ticker": ticker.upper(),
        "currency": df.attrs.get("currency"),
        "months": months,
        "forecasts": n,
        "step_days": step,
        "period": {
            "from": first_date.strftime("%Y-%m-%d"),
            "to": last_date.strftime("%Y-%m-%d"),
        },
        # Headline numbers
        "direction_accuracy": _pct(dir_hits, n),
        "signal_accuracy": _pct(call_hits, calls),
        "signal_count": calls,
        # What a no-skill strategy would have scored: always guess the more common direction
        "baseline_accuracy": round(100 * max(base_up, 1 - base_up), 1),
        "baseline_label": "always UP" if base_up >= 0.5 else "always DOWN",
        "pct_periods_up": round(100 * base_up, 1),
        # Is the 90% range honest? Should be close to 90.
        "range_coverage": _pct(in_range, n),
        "median_abs_error_pct": round(100 * float(np.median(abs_err)), 2),
        "signals": {
            k: {"count": v["n"], "accuracy": _pct(v["hits"], v["n"])} for k, v in signals.items()
        },
        # Does stated confidence match reality? (BUY/SELL calls only)
        "calibration": [
            {
                "range": f"{int(lo * 100)}–{min(int(hi * 100), 100)}%",
                "count": b["n"],
                "avg_confidence": round(100 * b["conf_sum"] / b["n"], 1) if b["n"] else None,
                "actual_accuracy": _pct(b["hits"], b["n"]),
            }
            for b, (lo, hi) in zip(buckets, CONFIDENCE_BUCKETS)
        ],
    }


@ttl_cache(seconds=3600)
def run_backtest(ticker: str, months: int) -> dict | None:
    df = fetch_historical_prices(ticker, period="10y")
    if df is None:
        return None
    return backtest_history(ticker, df, months)
