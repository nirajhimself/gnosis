"""Train and evaluate a 1-month direction model, walk-forward, with a sealed holdout.

Usage:
    python -m ml.train            # development evaluation (2017-2024) only
    python -m ml.train --final    # also run the one-time 2025+ holdout and save the model

Protocol
- For each test year, train only on rows whose label window ends before the
  test year starts (embargo, so overlapping labels cannot leak).
- Test rows are sampled every 5 trading days, like the in-app backtest.
- Baseline (same as the Backtest page): for each ticker, always guess the
  direction that was more common in that ticker's test period (hindsight).
- 2025-01-01 onwards is never touched during development.
"""

import argparse
import json
import sys
import time
import warnings
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import yfinance as yf
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.services.predictor import forecast_from_history  # noqa: E402
from ml.features import FEATURES, MARKET_INDEX, build_features, market_of  # noqa: E402

warnings.filterwarnings("ignore")

UNIVERSE = [
    # US
    "AAPL", "MSFT", "NVDA", "TSLA", "AMZN", "GOOGL", "META", "JPM", "JNJ", "XOM", "WMT", "PG",
    "V", "UNH", "HD", "KO", "PEP", "DIS", "NFLX", "AMD", "INTC", "CSCO", "BAC",
    # India
    "RELIANCE.NS", "TCS.NS", "INFY.NS", "HDFCBANK.NS", "ICICIBANK.NS", "SBIN.NS", "RVNL.NS",
    "ITC.NS", "LT.NS", "BHARTIARTL.NS", "HINDUNILVR.NS", "AXISBANK.NS", "MARUTI.NS",
]
DEV_YEARS = range(2017, 2025)
DOWN_THRESHOLDS = (0.50, 0.45, 0.40)   # predict DOWN only if P(up) < threshold; chosen on dev only
HOLDOUT_START = pd.Timestamp("2025-01-01")
STEP = 5
ARTIFACT = Path(__file__).resolve().parent / "artifacts" / "direction_model.joblib"


def download(ticker: str) -> pd.DataFrame | None:
    h = yf.Ticker(ticker).history(period="max", interval="1d", auto_adjust=True)
    if h is None or h.empty:
        return None
    h.index = pd.to_datetime(h.index).tz_localize(None).normalize()
    h = h[h.index >= "2010-01-01"]
    return h[["Close", "Volume"]].dropna(subset=["Close"])


def load_dataset() -> pd.DataFrame:
    markets = {k: download(v) for k, v in MARKET_INDEX.items()}
    frames = []
    for t in UNIVERSE:
        df = download(t)
        if df is None or len(df) < 600:
            print(f"  skip {t}: not enough data")
            continue
        f = build_features(df, markets[market_of(t)])
        f["ticker"] = t
        frames.append(f)
    data = pd.concat(frames)
    data.index.name = "date"
    return data.reset_index()


def make_models():
    return {
        "logistic": make_pipeline(StandardScaler(), LogisticRegression(C=0.1, max_iter=2000)),
        "boosted_trees": HistGradientBoostingClassifier(
            max_depth=3, learning_rate=0.03, max_iter=300, min_samples_leaf=300,
            l2_regularization=1.0, random_state=0,
        ),
    }


def gbm_baseline_predictions(rows: pd.DataFrame, closes: dict) -> np.ndarray:
    """Current in-app statistical model: predicts up if P(up) > 0.5."""
    out = np.empty(len(rows))
    for k, (t, d) in enumerate(zip(rows["ticker"], rows["date"])):
        hist = closes[t].loc[:d].tail(253)
        f = forecast_from_history(t, hist.reset_index().rename(columns={"date": "Date"}), 1)
        out[k] = 1.0 if f and f["prob_up"] > 0.5 else 0.0
    return out


def walk_forward(data: pd.DataFrame, test_periods: list[tuple[pd.Timestamp, pd.Timestamp]]) -> pd.DataFrame:
    labelled = data.dropna(subset=["y"] + FEATURES[:-8])  # require price features
    preds = []
    for start, end in test_periods:
        train = labelled[labelled["label_end"] < start]
        test = labelled[(labelled["date"] >= start) & (labelled["date"] < end)]
        test = test[test.groupby("ticker").cumcount() % STEP == 0]
        if test.empty:
            continue
        out = test[["date", "ticker", "y"]].copy()
        for name, model in make_models().items():
            model.fit(train[FEATURES].fillna(0), train["y"])
            p_up = model.predict_proba(test[FEATURES].fillna(0))[:, 1]
            for th in DOWN_THRESHOLDS:
                out[f"{name}@{th:.2f}"] = (p_up >= th).astype(float)
        print(f"  {start.date()}..{end.date()}: train {len(train):,} rows, test {len(out):,}")
        preds.append(out)
    return pd.concat(preds)


def score(preds: pd.DataFrame, models: list[str]) -> dict:
    rows = []
    for t, g in preds.groupby("ticker"):
        up = g["y"].mean()
        r = {"ticker": t, "n": len(g), "baseline": max(up, 1 - up), "always_up": up}
        for m in models:
            r[m] = (g[m] == g["y"]).mean()
            downs = g[g[m] == 0]
            r[f"{m}#down_n"] = len(downs)
            r[f"{m}#down_hits"] = (downs["y"] == 0).sum()
        rows.append(r)
    per = pd.DataFrame(rows)
    summary = {
        "tickers": len(per),
        "forecasts": int(per["n"].sum()),
        "baseline_accuracy": round(100 * np.average(per["baseline"], weights=per["n"]), 2),
        "always_up_accuracy": round(100 * np.average(per["always_up"], weights=per["n"]), 2),
    }
    for m in models:
        edge = per[m] - per["baseline"]
        summary[m] = {
            "accuracy": round(100 * np.average(per[m], weights=per["n"]), 2),
            "edge_vs_baseline_pts": round(100 * np.average(edge, weights=per["n"]), 2),
            "tickers_beating_baseline": int((edge > 0).sum()),
            "beats_always_up_pts": round(100 * np.average(per[m] - per["always_up"], weights=per["n"]), 2),
            "down_calls": int(per[f"{m}#down_n"].sum()),
            "down_call_accuracy": round(100 * per[f"{m}#down_hits"].sum() / max(1, per[f"{m}#down_n"].sum()), 1),
        }
    return {"summary": summary, "per_ticker": per}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--final", action="store_true", help="run the sealed 2025+ holdout and save the model")
    args = ap.parse_args()

    t0 = time.time()
    print("Downloading data...")
    data = load_dataset()
    closes = {t: g.set_index("date")["close"].rename("Close") for t, g in data.groupby("ticker")}
    print(f"  {data['ticker'].nunique()} tickers, {len(data):,} rows ({time.time() - t0:.0f}s)")

    models = ["current_gbm"] + [f"{m}@{th:.2f}" for m in ("logistic", "boosted_trees") for th in DOWN_THRESHOLDS]

    print("\nDevelopment walk-forward (2017-2024):")
    dev_periods = [(pd.Timestamp(f"{y}-01-01"), pd.Timestamp(f"{y + 1}-01-01")) for y in DEV_YEARS]
    dev = walk_forward(data, dev_periods)
    dev["current_gbm"] = gbm_baseline_predictions(dev, closes)
    dev_res = score(dev, models)
    print(json.dumps(dev_res["summary"], indent=2))

    if not args.final:
        return

    print("\nSEALED HOLDOUT (2025-01-01 onward), single run:")
    hold = walk_forward(data, [(HOLDOUT_START, pd.Timestamp("2100-01-01"))])
    hold["current_gbm"] = gbm_baseline_predictions(hold, closes)
    hold_res = score(hold, models)
    print(json.dumps(hold_res["summary"], indent=2))
    print("\nPer ticker (holdout):")
    print(hold_res["per_ticker"].round(3).to_string(index=False))

    # Save the boosted model trained on everything labelled before the holdout, plus results
    labelled = data.dropna(subset=["y"] + FEATURES[:-8])
    final = make_models()["boosted_trees"].fit(
        labelled.loc[labelled["label_end"] < HOLDOUT_START, FEATURES].fillna(0),
        labelled.loc[labelled["label_end"] < HOLDOUT_START, "y"],
    )
    ARTIFACT.parent.mkdir(exist_ok=True)
    joblib.dump({"model": final, "features": FEATURES, "dev": dev_res["summary"], "holdout": hold_res["summary"]}, ARTIFACT)
    print(f"\nSaved {ARTIFACT} ({time.time() - t0:.0f}s total)")


if __name__ == "__main__":
    main()
