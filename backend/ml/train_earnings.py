"""Do earnings surprises + earnings yield help predict 3-month market-beating stocks?

Pre-registered protocol (fixed before running):
- Universe: current S&P 100 + Nifty 50 members with data (survivorship-biased: today's members).
- Ticker holdout: 30% of tickers, random with seed 42, stratified US/India. Never used for
  training, tuning or development scoring. Scored ONCE at the end.
- Target: 63-trading-day log return beats the market (S&P 500 / Nifty 50).
- Walk-forward by year 2012-2026 on development tickers; embargo = label must end before
  the test year starts. Holdout tickers are predicted by models trained on development
  tickers only, using the same yearly walk-forward.
- Rows: every 5th trading day, only where price AND earnings features exist, so all
  methods are scored on identical rows.
- Fair baseline: the stock's majority 3-month outcome over its past 3 years (past data only).
- Candidates (price+earnings): logistic, boosted_trees. Reference: price-only boosted_trees.
- Select the candidate with the best development edge over the fair baseline.
- WIN = selected model beats the fair baseline on holdout tickers AND the 95% block-bootstrap
  interval (whole months resampled) is above zero.

Usage: python -m ml.train_earnings
"""

import pickle
import sys
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import yfinance as yf
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ml.earnings import CACHE, EARNINGS_FEATURES, earnings_features, fetch_earnings  # noqa: E402
from ml.features import FEATURES as PRICE_FEATURES, MARKET_INDEX, build_features, market_of  # noqa: E402

warnings.filterwarnings("ignore")

HORIZON = 63
STEP = 5
TEST_YEARS = range(2012, 2027)
SEED = 42
HOLDOUT_FRACTION = 0.30
BOOTSTRAP = 2000

US = """AAPL ABBV ABT ACN ADBE AIG AMD AMGN AMT AMZN AVGO AXP BA BAC BK BKNG BLK BMY BRK-B C CAT
CHTR CL CMCSA COF COP COST CRM CSCO CVS CVX DE DHR DIS DUK EMR F FDX GD GE GILD GM GOOGL GS HD HON
IBM INTC INTU JNJ JPM KHC KO LIN LLY LMT LOW MA MCD MDLZ MDT MET META MMM MO MRK MS MSFT NEE NFLX NKE
NVDA ORCL PEP PFE PG PM PYPL QCOM RTX SBUX SCHW SO SPG T TGT TMO TMUS TSLA TXN UNH UNP UPS USB V VZ
WFC WMT XOM""".split()
IN = [t + ".NS" for t in """RELIANCE TCS HDFCBANK ICICIBANK INFY HINDUNILVR ITC SBIN BHARTIARTL
KOTAKBANK LT AXISBANK ASIANPAINT MARUTI SUNPHARMA TITAN ULTRACEMCO BAJFINANCE NESTLEIND WIPRO HCLTECH
POWERGRID NTPC ONGC M&M TATASTEEL JSWSTEEL ADANIPORTS TECHM GRASIM INDUSINDBK HINDALCO DIVISLAB
DRREDDY CIPLA BRITANNIA EICHERMOT COALINDIA BPCL HEROMOTOCO APOLLOHOSP TATACONSUM SBILIFE HDFCLIFE
BAJAJFINSV BAJAJ-AUTO UPL SHREECEM""".split()]

ALL_FEATURES = PRICE_FEATURES + EARNINGS_FEATURES


def prices(ticker):
    CACHE.mkdir(exist_ok=True)
    path = CACHE / f"px_{ticker.replace('^', '_')}.pkl"
    if path.exists():
        return pickle.loads(path.read_bytes())
    h = yf.Ticker(ticker).history(period="max", interval="1d", auto_adjust=True)
    if h is not None and not h.empty:
        h.index = pd.to_datetime(h.index).tz_localize(None).normalize()
        h = h[h.index >= "2005-01-01"][["Close", "Volume"]].dropna(subset=["Close"])
    else:
        h = None
    path.write_bytes(pickle.dumps(h))
    return h


def split_tickers(tickers):
    rng = np.random.default_rng(SEED)
    hold = set()
    for group in ([t for t in tickers if market_of(t) == "US"], [t for t in tickers if market_of(t) == "IN"]):
        group = sorted(group)
        k = round(len(group) * HOLDOUT_FRACTION)
        hold |= set(rng.choice(group, size=k, replace=False))
    return sorted(set(tickers) - hold), sorted(hold)


def load():
    markets = {k: prices(v) for k, v in MARKET_INDEX.items()}
    frames, skipped = [], []
    for t in US + IN:
        px, e = prices(t), fetch_earnings(t)
        if px is None or len(px) < 1000 or e is None or len(e) < 8:
            skipped.append(t)
            continue
        mkt = markets[market_of(t)]
        f = build_features(px, mkt, horizon=HORIZON)
        ef = earnings_features(e, px["Close"], mkt["Close"])
        f = f.join(ef)
        f["fair_baseline"] = (f["rel_r63"] > 0).astype(float).where(f["rel_r63"].notna()) \
            .rolling(756, min_periods=504).mean().ge(0.5).astype(float)
        f["fair_ok"] = (f["rel_r63"].notna().rolling(756).sum() >= 504)
        f["ticker"] = t
        frames.append(f)
    data = pd.concat(frames).rename_axis("date").reset_index()
    need = ["y_rel", "r252", "rel_r252", "vol63", "ma200_gap", "sue_last", "earn_yield", "ear"]
    data = data.dropna(subset=need)
    data = data[data["fair_ok"]]
    return data, skipped


def models():
    return {
        "logistic": lambda: make_pipeline(StandardScaler(), LogisticRegression(C=0.1, max_iter=3000)),
        "boosted_trees": lambda: HistGradientBoostingClassifier(
            max_depth=3, learning_rate=0.03, max_iter=300, min_samples_leaf=300,
            l2_regularization=1.0, random_state=0),
    }


def walk_forward(data, train_tickers, test_tickers, specs):
    """specs: {name: (model_key, feature_list)}"""
    train_pool = data[data["ticker"].isin(train_tickers)]
    test_pool = data[data["ticker"].isin(test_tickers)]
    outs = []
    for y in TEST_YEARS:
        start, end = pd.Timestamp(f"{y}-01-01"), pd.Timestamp(f"{y + 1}-01-01")
        train = train_pool[train_pool["label_end"] < start]
        test = test_pool[(test_pool["date"] >= start) & (test_pool["date"] < end)]
        test = test[test.groupby("ticker").cumcount() % STEP == 0]
        if test.empty or len(train) < 5000:
            continue
        out = test[["date", "ticker", "y_rel", "excess_ret", "fair_baseline"]].copy()
        for name, (key, feats) in specs.items():
            m = models()[key]().fit(train[feats].fillna(0), train["y_rel"])
            out[name] = (m.predict_proba(test[feats].fillna(0))[:, 1] >= 0.5).astype(float)
        outs.append(out)
    return pd.concat(outs)


def report(preds, methods, title, rng):
    base = 100 * (preds["fair_baseline"] == preds["y_rel"]).mean()
    months = preds["date"].dt.to_period("M")
    print(f"\n{title}: {len(preds):,} forecasts, {preds['ticker'].nunique()} stocks, {months.nunique()} months "
          f"({preds['date'].min().date()}..{preds['date'].max().date()})")
    print(f"fair baseline: {base:.2f}%   (share that beat the market: {100 * preds['y_rel'].mean():.1f}%)")
    print(f"{'method':24} {'acc':>6} {'edge':>7} {'95% CI (months)':>18} {'stocks ahead':>13} {'spread/3mo':>11}")
    res = {}
    for m in methods:
        hit = (preds[m] == preds["y_rel"]).astype(float)
        diff = hit - (preds["fair_baseline"] == preds["y_rel"]).astype(float)
        g = diff.groupby(months).agg(["sum", "count"])
        s, c = g["sum"].to_numpy(), g["count"].to_numpy()
        idx = rng.integers(0, len(s), size=(BOOTSTRAP, len(s)))
        boot = 100 * s[idx].sum(1) / c[idx].sum(1)
        lo, hi = np.percentile(boot, [2.5, 97.5])
        per = diff.groupby(preds["ticker"]).mean()
        picked, rest = preds[preds[m] == 1], preds[preds[m] == 0]
        spread = 100 * (np.expm1(picked["excess_ret"]).mean() - np.expm1(rest["excess_ret"]).mean())
        acc = 100 * hit.mean()
        res[m] = {"acc": acc, "edge": acc - base, "lo": lo, "hi": hi}
        print(f"{m:24} {acc:>6.2f} {acc - base:>+7.2f} {f'[{lo:+.2f}, {hi:+.2f}]':>18} "
              f"{f'{(per > 0).sum()}/{len(per)}':>13} {spread:>10.2f}%")
    return res


def main():
    t0 = time.time()
    rng = np.random.default_rng(0)
    print("Loading prices + earnings (cached after first run)...")
    data, skipped = load()
    tickers = sorted(data["ticker"].unique())
    dev_t, hold_t = split_tickers(tickers)
    print(f"  {len(tickers)} stocks usable, skipped {len(skipped)}: {' '.join(skipped) or '-'}")
    print(f"  development {len(dev_t)} stocks, holdout {len(hold_t)} stocks ({time.time() - t0:.0f}s)")

    specs = {
        "price_only_trees": ("boosted_trees", PRICE_FEATURES),
        "earn_logistic": ("logistic", ALL_FEATURES),
        "earn_boosted_trees": ("boosted_trees", ALL_FEATURES),
    }
    candidates = ["earn_logistic", "earn_boosted_trees"]

    # Development: train on dev tickers, test on dev tickers (walk-forward in time)
    dev = walk_forward(data, dev_t, dev_t, specs)
    dev_res = report(dev, list(specs), "DEVELOPMENT (dev stocks, walk-forward 2012-2026)", rng)
    best = max(candidates, key=lambda m: dev_res[m]["edge"])
    print(f"\nSelected on development: {best} (edge {dev_res[best]['edge']:+.2f} pts)")

    # Holdout: train on dev tickers only, predict never-seen holdout tickers
    print("\nHOLDOUT STOCKS, single run:")
    hold = walk_forward(data, dev_t, hold_t, {"price_only_trees": specs["price_only_trees"], best: specs[best]})
    hold_res = report(hold, ["price_only_trees", best], "HOLDOUT (unseen stocks)", rng)

    r = hold_res[best]
    if r["edge"] > 0 and r["lo"] > 0:
        verdict = "WIN: beats the fair baseline on unseen stocks, interval above zero."
    elif r["edge"] > 0:
        verdict = "Positive edge, but NOT distinguishable from luck (interval includes zero)."
    else:
        verdict = "LOSS: does not beat the fair baseline on unseen stocks."
    adds = hold_res[best]["edge"] - hold_res["price_only_trees"]["edge"]
    print(f"\nVERDICT ({best}): {verdict}")
    print(f"Earnings features vs price-only on holdout: {adds:+.2f} pts")
    print(f"({time.time() - t0:.0f}s)")


if __name__ == "__main__":
    main()
