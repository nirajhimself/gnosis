"""Point-in-time earnings features from Yahoo's free earnings history.

Each earnings event becomes usable only from the 3rd trading day after the
announcement date, so nothing is used before the market could have known it.
"""

import pickle
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import yfinance as yf

warnings.filterwarnings("ignore")
CACHE = Path(__file__).resolve().parent / "cache"

EARNINGS_FEATURES = [
    "sue_last", "sue_avg4", "beats_4", "eps_yoy", "earn_yield", "ear", "days_since_earn",
]


def fetch_earnings(ticker: str) -> pd.DataFrame | None:
    CACHE.mkdir(exist_ok=True)
    path = CACHE / f"earn_{ticker.replace('^', '_')}.pkl"
    if path.exists():
        return pickle.loads(path.read_bytes())
    try:
        e = yf.Ticker(ticker).get_earnings_dates(limit=100)
    except Exception:
        e = None
    if e is not None:
        e = e.dropna(subset=["Reported EPS"])
        e.index = pd.to_datetime([d.date() for d in e.index])  # local announcement date
        e = e[~e.index.duplicated()].sort_index()
        e = e if len(e) else None
    path.write_bytes(pickle.dumps(e))
    return e


def earnings_features(e: pd.DataFrame, close: pd.Series, mkt_close: pd.Series) -> pd.DataFrame:
    """Daily earnings features aligned to close.index (NaN where nothing is known yet)."""
    dates = close.index
    est, rep = e["EPS Estimate"], e["Reported EPS"]
    surprise = e["Surprise(%)"].where(e["Surprise(%)"].notna(), 100 * (rep - est) / est.abs())
    ev = pd.DataFrame({
        "eps": rep,
        "sue_last": surprise.clip(-100, 100),
    })
    ev["sue_avg4"] = ev["sue_last"].rolling(4, min_periods=2).mean()
    ev["beats_4"] = (ev["sue_last"] > 0).astype(float).rolling(4, min_periods=2).sum()
    ev["eps_ttm"] = ev["eps"].rolling(4).sum()
    ev["eps_yoy"] = ((ev["eps"] - ev["eps"].shift(4)) / ev["eps"].shift(4).abs()).clip(-5, 5)

    logc, logm = np.log(close), np.log(mkt_close.reindex(dates, method="ffill"))
    rows = []
    for ann_date, r in ev.iterrows():
        pre = dates[dates < ann_date]                  # last close before the announcement day
        post = dates[dates > ann_date]                 # trading days after it
        if len(pre) == 0 or len(post) < 3:
            continue
        p0, p1 = pre[-1], post[2]                      # usable from the 3rd trading day after
        ear = (logc[p1] - logc[p0]) - (logm[p1] - logm[p0])
        rows.append({"effective": p1, **r.to_dict(), "ear": ear})
    if not rows:
        return pd.DataFrame(index=dates, columns=EARNINGS_FEATURES, dtype=float)

    events = pd.DataFrame(rows).sort_values("effective")
    daily = pd.merge_asof(
        pd.DataFrame({"date": dates}), events, left_on="date", right_on="effective", direction="backward"
    ).set_index("date")
    daily["days_since_earn"] = (daily.index - daily["effective"]).dt.days
    daily["earn_yield"] = (daily["eps_ttm"] / close).clip(-0.5, 0.5)
    stale = daily["days_since_earn"] > 200             # no report in ~2 quarters: treat as unknown
    out = daily[EARNINGS_FEATURES].astype(float)
    out[stale] = np.nan
    return out
