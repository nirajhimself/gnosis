"""Feature engineering shared by training and live inference.

Every feature at row t uses only prices/volumes up to and including day t.
"""

import numpy as np
import pandas as pd

HORIZON_DAYS = 21  # 1 month of trading days

FEATURES = [
    "r5", "r21", "r63", "r126", "r252",
    "vol21", "vol63", "vol_ratio",
    "ma50_gap", "ma200_gap", "rsi14", "dd252", "volume_trend",
    "mkt_r21", "mkt_r63", "mkt_r126", "mkt_vol21", "mkt_ma200_gap",
    "rel_r63", "rel_r126", "up_rate_3y",
    "rel_r21", "rel_r252", "beat_rate_3y",
]

MARKET_INDEX = {"US": "^GSPC", "IN": "^NSEI"}


def market_of(ticker: str) -> str:
    return "IN" if ticker.upper().endswith((".NS", ".BO")) else "US"


def _rsi(close: pd.Series, n: int = 14) -> pd.Series:
    delta = close.diff()
    gain = delta.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    rs = gain / loss.replace(0, np.nan)
    return 100 - 100 / (1 + rs)


def _price_features(close: pd.Series, volume: pd.Series | None = None) -> pd.DataFrame:
    logc = np.log(close)
    ret = logc.diff()
    f = pd.DataFrame(index=close.index)
    for n in (5, 21, 63, 126, 252):
        f[f"r{n}"] = logc - logc.shift(n)
    f["vol21"] = ret.rolling(21).std()
    f["vol63"] = ret.rolling(63).std()
    f["vol_ratio"] = f["vol21"] / f["vol63"]
    f["ma50_gap"] = close / close.rolling(50).mean() - 1
    f["ma200_gap"] = close / close.rolling(200).mean() - 1
    f["rsi14"] = _rsi(close)
    f["dd252"] = close / close.rolling(252).max() - 1
    # The stock's own track record: share of past 1-month windows that ended higher
    # (r21 at day s only uses prices up to s, so this is known at time t)
    f["up_rate_3y"] = (f["r21"] > 0).astype(float).where(f["r21"].notna()).rolling(756, min_periods=252).mean()
    if volume is not None:
        v = volume.replace(0, np.nan)
        f["volume_trend"] = np.log(v.rolling(20).mean() / v.rolling(120).mean())
    else:
        f["volume_trend"] = np.nan
    return f


def build_features(stock: pd.DataFrame, market: pd.DataFrame, horizon: int = HORIZON_DAYS) -> pd.DataFrame:
    """stock/market: DataFrames indexed by date with 'Close' (and 'Volume' for stock).

    Returns features (and, where the future is known, the label) indexed by date.
    """
    s = _price_features(stock["Close"], stock.get("Volume"))
    m = _price_features(market["Close"]).reindex(s.index, method="ffill")
    for col in ("r21", "r63", "r126", "r252", "vol21", "ma200_gap"):
        s[f"mkt_{col}"] = m[col]
    for n in (21, 63, 126, 252):
        s[f"rel_r{n}"] = s[f"r{n}"] - s[f"mkt_r{n}"]
    # Share of past 1-month windows in which the stock beat its market (past data only)
    s["beat_rate_3y"] = (s["rel_r21"] > 0).astype(float).where(s["rel_r21"].notna()).rolling(756, min_periods=252).mean()

    close = stock["Close"]
    s["close"] = close
    s["fwd_close"] = close.shift(-horizon)
    s["label_end"] = pd.Series(close.index, index=close.index).shift(-horizon)
    s["y"] = (s["fwd_close"] > close).astype(float).where(s["fwd_close"].notna())

    # Relative target: did the stock beat its market over the next month?
    mkt_close = market["Close"].reindex(s.index, method="ffill")
    s["fwd_ret"] = np.log(s["fwd_close"] / close)
    s["mkt_fwd_ret"] = np.log(mkt_close.shift(-horizon) / mkt_close)
    s["excess_ret"] = s["fwd_ret"] - s["mkt_fwd_ret"]
    s["y_rel"] = (s["excess_ret"] > 0).astype(float).where(s["excess_ret"].notna())
    return s
