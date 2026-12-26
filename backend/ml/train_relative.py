"""Will this stock beat its market (S&P 500 / Nifty 50) over the next month?

Pre-registered protocol (decided before any results were seen):
- Walk-forward by year on 2017-2024, embargoed so no label overlaps the test year.
- Test rows every 5 trading days. Fixed 0.5 cut-off, no threshold tuning.
- Baselines: per-ticker hindsight majority (as on the Backtest page), coin flip,
  and the classic momentum rule (beat the market over the past 6 months).
- Pick the model with the best development edge over the hindsight baseline.
  Only if that edge is positive is it run ONCE on the sealed 2025+ holdout.

Usage: python -m ml.train_relative
"""

import json
import sys
import time
import warnings
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ml.features import FEATURES  # noqa: E402
from ml.train import HOLDOUT_START, STEP, load_dataset, make_models  # noqa: E402

warnings.filterwarnings("ignore")

DEV_YEARS = range(2017, 2025)
ARTIFACT = Path(__file__).resolve().parent / "artifacts" / "relative_model.joblib"
REQUIRED = ["r252", "rel_r252", "mkt_r252", "vol63", "ma200_gap"]


def predict_periods(data, periods, model_names):
    labelled = data.dropna(subset=["y_rel"] + REQUIRED)
    out_all = []
    for start, end in periods:
        train = labelled[labelled["label_end"] < start]
        test = labelled[(labelled["date"] >= start) & (labelled["date"] < end)]
        test = test[test.groupby("ticker").cumcount() % STEP == 0]
        if test.empty:
            continue
        out = test[["date", "ticker", "y_rel", "excess_ret"]].copy()
        out["momentum_rule"] = (test["rel_r126"] > 0).astype(float)
        for name in model_names:
            model = make_models()[name].fit(train[FEATURES].fillna(0), train["y_rel"])
            out[name] = (model.predict_proba(test[FEATURES].fillna(0))[:, 1] >= 0.5).astype(float)
        print(f"  {start.date()}..{end.date()}: train {len(train):,}, test {len(out):,}")
        out_all.append(out)
    return pd.concat(out_all)


def score(preds, methods):
    per = []
    for t, g in preds.groupby("ticker"):
        beat = g["y_rel"].mean()
        r = {"ticker": t, "n": len(g), "baseline": max(beat, 1 - beat)}
        for m in methods:
            r[m] = (g[m] == g["y_rel"]).mean()
        per.append(r)
    per = pd.DataFrame(per)
    w = per["n"]
    summary = {
        "tickers": len(per),
        "forecasts": int(w.sum()),
        "hindsight_baseline": round(100 * np.average(per["baseline"], weights=w), 2),
        "coin_flip": 50.0,
    }
    for m in methods:
        edge = per[m] - per["baseline"]
        picked, rest = preds[preds[m] == 1], preds[preds[m] == 0]
        # Average monthly excess return of "beats market" picks minus "lags market" picks
        spread = 100 * (np.expm1(picked["excess_ret"]).mean() - np.expm1(rest["excess_ret"]).mean())
        summary[m] = {
            "accuracy": round(100 * np.average(per[m], weights=w), 2),
            "edge_vs_hindsight_pts": round(100 * np.average(edge, weights=w), 2),
            "edge_vs_coin_pts": round(100 * np.average(per[m], weights=w) - 50, 2),
            "tickers_beating_baseline": int((edge > 0).sum()),
            "monthly_spread_pct": round(float(spread), 2),
            "pct_predicted_beat": round(100 * preds[m].mean(), 1),
        }
    return summary, per


def table(summary, title):
    print(f"\n{title}: {summary['forecasts']:,} forecasts, {summary['tickers']} stocks, "
          f"hindsight baseline {summary['hindsight_baseline']}%, coin 50%")
    print(f"{'method':16} {'acc':>6} {'vs hindsight':>13} {'vs coin':>8} {'beat/n':>7} {'spread/mo':>10} {'% said beat':>12}")
    for k, v in summary.items():
        if isinstance(v, dict):
            print(f"{k:16} {v['accuracy']:>6} {v['edge_vs_hindsight_pts']:>13} {v['edge_vs_coin_pts']:>8} "
                  f"{v['tickers_beating_baseline']:>7} {v['monthly_spread_pct']:>9}% {v['pct_predicted_beat']:>11}%")


def main():
    t0 = time.time()
    print("Downloading data...")
    data = load_dataset()
    print(f"  {data['ticker'].nunique()} tickers, {len(data):,} rows")

    models = ["logistic", "boosted_trees"]
    methods = ["momentum_rule"] + models

    print("\nDevelopment walk-forward (2017-2024):")
    dev = predict_periods(data, [(pd.Timestamp(f"{y}-01-01"), pd.Timestamp(f"{y + 1}-01-01")) for y in DEV_YEARS], models)
    dev_summary, _ = score(dev, methods)
    table(dev_summary, "DEVELOPMENT 2017-2024")

    best = max(models, key=lambda m: dev_summary[m]["edge_vs_hindsight_pts"])
    best_edge = dev_summary[best]["edge_vs_hindsight_pts"]
    print(f"\nSelected on development data: {best} (edge {best_edge:+} pts)")
    if best_edge <= 0:
        print("No model beats the hindsight baseline on development data. Holdout stays sealed.")
        return

    print("\nSEALED HOLDOUT (2025-01-01 onward), single run with the selected model:")
    hold = predict_periods(data, [(HOLDOUT_START, pd.Timestamp("2100-01-01"))], [best])
    hold_summary, hold_per = score(hold, ["momentum_rule", best])
    table(hold_summary, "HOLDOUT 2025+")
    print("\nPer stock (holdout):")
    print(hold_per.round(3).to_string(index=False))

    labelled = data.dropna(subset=["y_rel"] + REQUIRED)
    train = labelled[labelled["label_end"] < HOLDOUT_START]
    final = make_models()[best].fit(train[FEATURES].fillna(0), train["y_rel"])
    ARTIFACT.parent.mkdir(exist_ok=True)
    joblib.dump({"model": final, "name": best, "features": FEATURES,
                 "dev": dev_summary, "holdout": hold_summary}, ARTIFACT)
    print(f"\nSaved {ARTIFACT.name} ({time.time() - t0:.0f}s)")


if __name__ == "__main__":
    main()
