"""Beat-the-market model vs a FAIR, past-only baseline, judged on the sealed holdout.

Pre-registered protocol (written before running):
- Target: stock's next-month return beats its market (S&P 500 / Nifty 50).
- Fair baseline: for each forecast, guess the outcome that was more common for
  that stock over its previous 3 years (beat_rate_3y >= 0.5). Uses past data only.
- Candidates: logistic, boosted_trees (fixed 0.5 cut-off). Momentum rule shown for reference.
- Select the candidate with the best 2017-2024 walk-forward edge over the fair baseline.
- Run the selected model ONCE on 2025-01-01 onward, whatever the development result.
- Win = positive holdout edge. A 95% block-bootstrap interval (resampling whole
  months) is reported; if it includes 0, the win is not distinguishable from luck.

Usage: python -m ml.train_fair
"""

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
CANDIDATES = ["logistic", "boosted_trees"]
REQUIRED = ["r252", "rel_r252", "mkt_r252", "vol63", "ma200_gap", "beat_rate_3y"]
ARTIFACT = Path(__file__).resolve().parent / "artifacts" / "relative_model.joblib"
BOOTSTRAP = 2000


def predict(data, periods, models):
    labelled = data.dropna(subset=["y_rel"] + REQUIRED)
    outs = []
    for start, end in periods:
        train = labelled[labelled["label_end"] < start]
        test = labelled[(labelled["date"] >= start) & (labelled["date"] < end)]
        test = test[test.groupby("ticker").cumcount() % STEP == 0]
        if test.empty:
            continue
        out = test[["date", "ticker", "y_rel", "excess_ret"]].copy()
        out["fair_baseline"] = (test["beat_rate_3y"] >= 0.5).astype(float)
        out["momentum_rule"] = (test["rel_r126"] > 0).astype(float)
        for name in models:
            m = make_models()[name].fit(train[FEATURES].fillna(0), train["y_rel"])
            out[name] = (m.predict_proba(test[FEATURES].fillna(0))[:, 1] >= 0.5).astype(float)
        print(f"  {start.date()}..{end.date()}: train {len(train):,}, test {len(out):,}")
        outs.append(out)
    return pd.concat(outs)


def edge_ci(preds, method, rng):
    """95% interval for (method accuracy - fair baseline accuracy), resampling months."""
    hit = (preds[method] == preds["y_rel"]).astype(float) - (preds["fair_baseline"] == preds["y_rel"]).astype(float)
    month = preds["date"].dt.to_period("M")
    by_month = hit.groupby(month).agg(["sum", "count"])
    sums, counts = by_month["sum"].to_numpy(), by_month["count"].to_numpy()
    idx = rng.integers(0, len(sums), size=(BOOTSTRAP, len(sums)))
    boot = sums[idx].sum(1) / counts[idx].sum(1)
    return 100 * np.percentile(boot, 2.5), 100 * np.percentile(boot, 97.5)


def report(preds, methods, title, rng):
    base_acc = 100 * (preds["fair_baseline"] == preds["y_rel"]).mean()
    print(f"\n{title}: {len(preds):,} forecasts, {preds['ticker'].nunique()} stocks, "
          f"{preds['date'].dt.to_period('M').nunique()} months")
    print(f"fair baseline accuracy: {base_acc:.2f}%   (stocks that beat the market: {100 * preds['y_rel'].mean():.1f}%)")
    print(f"{'method':15} {'acc':>6} {'edge':>7} {'95% CI (months)':>18} {'stocks ahead':>13} {'spread/mo':>10}")
    res = {}
    for m in methods:
        acc = 100 * (preds[m] == preds["y_rel"]).mean()
        lo, hi = edge_ci(preds, m, rng)
        per = preds.groupby("ticker").apply(
            lambda g: (g[m] == g["y_rel"]).mean() - (g["fair_baseline"] == g["y_rel"]).mean())
        picked, rest = preds[preds[m] == 1], preds[preds[m] == 0]
        spread = 100 * (np.expm1(picked["excess_ret"]).mean() - np.expm1(rest["excess_ret"]).mean()) if len(rest) else float("nan")
        res[m] = {"accuracy": round(acc, 2), "edge": round(acc - base_acc, 2), "ci": (round(lo, 2), round(hi, 2)),
                  "stocks_ahead": f"{int((per > 0).sum())}/{len(per)}", "spread": round(float(spread), 2)}
        print(f"{m:15} {acc:>6.2f} {acc - base_acc:>+7.2f} {f'[{lo:+.2f}, {hi:+.2f}]':>18} "
              f"{res[m]['stocks_ahead']:>13} {spread:>9.2f}%")
    return base_acc, res


def main():
    t0 = time.time()
    rng = np.random.default_rng(0)
    print("Downloading data...")
    data = load_dataset()

    print("\nDevelopment walk-forward (2017-2024):")
    dev = predict(data, [(pd.Timestamp(f"{y}-01-01"), pd.Timestamp(f"{y + 1}-01-01")) for y in DEV_YEARS], CANDIDATES)
    _, dev_res = report(dev, ["momentum_rule"] + CANDIDATES, "DEVELOPMENT 2017-2024", rng)

    best = max(CANDIDATES, key=lambda m: dev_res[m]["edge"])
    print(f"\nSelected on development data: {best} (dev edge {dev_res[best]['edge']:+.2f} pts)")

    print("\nSEALED HOLDOUT (2025-01-01 onward), single run:")
    hold = predict(data, [(HOLDOUT_START, pd.Timestamp("2100-01-01"))], [best])
    base, hold_res = report(hold, ["momentum_rule", best], "HOLDOUT 2025+", rng)

    r = hold_res[best]
    if r["edge"] > 0 and r["ci"][0] > 0:
        verdict = "WIN: beats the fair baseline, and the interval excludes zero."
    elif r["edge"] > 0:
        verdict = "Positive edge, but NOT distinguishable from luck (interval includes zero)."
    else:
        verdict = "LOSS: does not beat the fair baseline on the holdout."
    print(f"\nVERDICT for {best}: {verdict}")

    if r["edge"] > 0 and r["ci"][0] > 0:
        labelled = data.dropna(subset=["y_rel"] + REQUIRED)
        final = make_models()[best].fit(labelled[FEATURES].fillna(0), labelled["y_rel"])
        ARTIFACT.parent.mkdir(exist_ok=True)
        joblib.dump({"model": final, "name": best, "features": FEATURES, "dev": dev_res, "holdout": hold_res,
                     "holdout_baseline": base}, ARTIFACT)
        print(f"Saved {ARTIFACT.name}")
    print(f"({time.time() - t0:.0f}s)")


if __name__ == "__main__":
    main()
