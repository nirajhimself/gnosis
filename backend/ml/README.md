# Model research: can we beat simple baselines?

This folder is a test harness for stock-prediction ideas. Its job is to find
out whether a model **really** beats simple baselines on data it has never
seen, not to make a model look good.

**Short answer so far: no.** Four honest attempts, using free data, found no
model that beats a fair baseline out of sample. Details below.

## Why a harness like this matters

A model that just says "tomorrow's price = today's price" scores **98.5%**
"accuracy" if accuracy means 1 − average % error. That is where many
"95% accurate" stock-prediction claims come from. What matters is whether a
model predicts *direction* better than a no-skill rule, on data it never saw.

## Rules every experiment follows

- **Walk-forward:** for each test year, models train only on earlier data.
- **Embargo:** a training row is used only if its outcome was known before
  the test period starts, so overlapping labels cannot leak the answer.
- **Point-in-time features:** every feature at day *t* uses only data known
  at *t*. Earnings count from the 3rd trading day after the announcement.
- **Rules written before running:** target, baselines, candidates, selection
  rule and win condition are fixed in each script's docstring before any
  result is seen.
- **Sealed holdout:** a final test, run once. Either a later time period or a
  random 30% of stocks the models never trained or were tuned on.
- **Uncertainty:** 95% intervals from a block bootstrap that resamples whole
  months, because nearby forecasts overlap and are not independent.

## Results

| # | Question | Data | Baseline | Result |
|---|---|---|---|---|
| 1 | Will the stock rise over 1 month? (`train.py`) | Prices | "Always UP" (60.2%) | Every model lost: best was logistic regression, −0.8 pts. DOWN calls were right only 26–38% of the time. |
| 2 | Will it beat its market over 1 month? (`train_relative.py`) | Prices | Hindsight majority (54.4%) | Best was boosted trees, −2.2 pts. It beat a coin flip by ~2 pts. Holdout not run. |
| 3 | Same, against a fair past-only baseline (`train_fair.py`) | Prices | Past-3-year majority (51.7% dev / 50.5% holdout) | +0.5 pts on 2017–2024 (interval included 0), then **−2.1 pts** on the sealed 2025–2026 holdout. |
| 4 | Will it beat its market over 3 months? (`train_earnings.py`) | Prices + earnings surprises + earnings yield | Past-3-year majority (52.2%) | **−0.4 pts** on 43 never-seen stocks. Earnings features added +0.1 pts over price-only, which is noise. |

Universes: 36 large US and Indian stocks for tests 1–3; 146 stocks (S&P 100 +
Nifty 50) for test 4. The current app model (drift and volatility) scored
54.1% on direction in test 1, against 60.2% for "always UP".

### Things to know before reusing these results

- **The 2025–2026 time holdout has been used** (test 3). New ideas need a fresh
  holdout: a different set of stocks, or data from 2027 onward.
- **Survivorship bias:** universes are *today's* index members, which favours
  companies that grew. That should make models look better, not worse.
- **Yahoo data:** EPS is the adjusted figure analysts forecast, and past
  values may have been revised. Free financial statements only go back to
  about 2022, so broader fundamentals (margins, debt, cash flow) could not be
  tested.
- **What the app's model is good at:** its 90% price range covered 88–89% of
  real outcomes in the in-app backtest. Volatility is predictable; direction,
  at these horizons and in these stocks, was not.

## Ideas that could still work (each needs a fresh holdout)

- Full fundamentals with history as originally reported (a paid source)
- Smaller, less-followed stocks, with trading costs in the backtest
- Longer horizons (6–12 months) for value and momentum effects
- Ranking stocks against each other instead of predicting each one alone

## Running it

```bash
cd backend
pip install -r requirements-ml.txt
python -m ml.train             # test 1 (development only; --final runs its holdout)
python -m ml.train_relative    # test 2
python -m ml.train_fair        # test 3 (runs the 2025+ holdout)
python -m ml.train_earnings    # test 4 (downloads ~150 stocks once, cached in ml/cache/)
```

| File | Purpose |
|---|---|
| `features.py` | Price, volatility, market and relative-strength features (past data only) |
| `earnings.py` | Point-in-time earnings-surprise, EPS-growth and earnings-yield features |
| `train*.py` | One script per experiment; each docstring states its rules |
