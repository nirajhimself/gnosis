"""Price history + forecasting.

The forecaster is a drift/volatility (geometric Brownian motion) model fitted on
recent daily log returns. It is deliberately simple and fast, and it reports its
own uncertainty instead of a made-up confidence number:

* expected price   = P0 * exp(mu * h)
* 90% price band   = P0 * exp(mu * h +/- 1.645 * sigma * sqrt(h))
* prob_up          = P(return > 0) under the fitted model
* confidence       = probability that the BUY/SELL/HOLD call is right:
                     BUY  -> P(price rises), SELL -> P(price falls),
                     HOLD -> P(price stays within its typical range), where the
                     typical range is +/-0.674 std devs of the horizon's moves
                     (the middle 50% for this stock's volatility)

Drift is shrunk toward zero because historical mean returns are a noisy
estimate of future returns.
"""

import logging
import math

import numpy as np
import pandas as pd
import yfinance as yf

from app.core.cache import ttl_cache

log = logging.getLogger(__name__)

TRADING_DAYS_PER_MONTH = 21
LOOKBACK_DAYS = 252          # ~1 trading year of returns
DRIFT_SHRINKAGE = 0.5        # keep half of the historical drift
Z_90 = 1.6449
SIGNAL_THRESHOLD_PCT = 2.0
SIGNAL_MIN_PROB = 0.55
Z_HOLD = 0.6745              # +/- this many std devs covers the middle 50% of moves


# =====================================
# 📊 FETCH HISTORICAL STOCK PRICES
# =====================================
@ttl_cache(seconds=600)
def _download(ticker: str, period: str) -> pd.DataFrame | None:
    # Ticker.history is safe to call from several threads; yf.download is not
    # (concurrent calls share global state and can mix up tickers).
    try:
        yt = yf.Ticker(ticker)
        raw = yt.history(period=period, interval="1d", auto_adjust=True)
        currency = (getattr(yt, "history_metadata", None) or {}).get("currency")
    except Exception as e:  # network / parsing errors from yfinance
        log.warning("Yahoo fetch error for %s: %s", ticker, e)
        return None

    if raw is None or raw.empty or "Close" not in raw.columns:
        log.info("No Yahoo data for %s", ticker)
        return None

    dates = pd.to_datetime(raw.index)
    if dates.tz is not None:
        dates = dates.tz_localize(None)
    df = pd.DataFrame({
        "Date": dates.normalize(),
        "Close": pd.to_numeric(raw["Close"].to_numpy(), errors="coerce"),
    }).dropna()
    if df.empty:
        return None
    df.attrs["currency"] = currency
    return df


def fetch_historical_prices(ticker: str, period: str = "2y") -> pd.DataFrame | None:
    """Daily closes with columns [Date, Close]; df.attrs["currency"] holds the
    trading currency (e.g. "USD", "INR"). Cached for 10 minutes."""
    df = _download(ticker.upper(), period)
    return None if df is None else df.copy()


# =====================================
# 🔮 FORECAST
# =====================================
def _norm_cdf(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def forecast_from_history(ticker: str, df: pd.DataFrame, months: int = 1) -> dict | None:
    closes = df["Close"].astype(float).to_numpy()
    if len(closes) < 60:
        return None

    log_returns = np.diff(np.log(closes[-(LOOKBACK_DAYS + 1):]))
    mu = float(np.mean(log_returns)) * DRIFT_SHRINKAGE
    sigma = float(np.std(log_returns, ddof=1))
    if not math.isfinite(sigma) or sigma <= 0:
        return None

    h = TRADING_DAYS_PER_MONTH * months
    current = float(closes[-1])
    exp_log = mu * h
    spread = sigma * math.sqrt(h)

    predicted = current * math.exp(exp_log)
    low = current * math.exp(exp_log - Z_90 * spread)
    high = current * math.exp(exp_log + Z_90 * spread)
    prob_up = _norm_cdf(exp_log / spread)
    pct = (predicted / current - 1) * 100

    if pct >= SIGNAL_THRESHOLD_PCT and prob_up >= SIGNAL_MIN_PROB:
        signal = "BUY"
    elif pct <= -SIGNAL_THRESHOLD_PCT and prob_up <= 1 - SIGNAL_MIN_PROB:
        signal = "SELL"
    else:
        signal = "HOLD"

    # HOLD band scales with volatility: a fixed +/-2% band is far narrower than a
    # normal month's move for most stocks, which made HOLD confidence look broken.
    band = Z_HOLD * spread
    hold_band_pct = (math.exp(band) - 1) * 100

    if signal == "BUY":
        confidence = prob_up
        basis = "P(price rises)"
    elif signal == "SELL":
        confidence = 1 - prob_up
        basis = "P(price falls)"
    else:
        confidence = _norm_cdf((band - exp_log) / spread) - _norm_cdf((-band - exp_log) / spread)
        basis = f"P(stays within ±{hold_band_pct:.1f}%)"

    return {
        "ticker": ticker.upper(),
        "currency": df.attrs.get("currency"),
        "current_price": round(current, 2),
        "predicted_price": round(predicted, 2),
        "price_range": {"low": round(low, 2), "high": round(high, 2), "interval": 0.9},
        "percent_change": round(pct, 2),
        "prob_up": round(prob_up, 3),
        "signal": signal,
        "confidence": round(confidence, 3),
        "confidence_basis": basis,
        "hold_band_pct": round(hold_band_pct, 2),
        "annualized_volatility": round(sigma * math.sqrt(252) * 100, 2),
        "months": months,
        "prediction_horizon": f"{months}_month",
        "as_of": df["Date"].iloc[-1].strftime("%Y-%m-%d"),
        "model": "drift-volatility (GBM)",
    }


def forecast_price(ticker: str, months: int = 1) -> dict | None:
    df = fetch_historical_prices(ticker)
    if df is None:
        return None
    return forecast_from_history(ticker, df, months)
