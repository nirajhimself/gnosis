# Gnosis

Statistical stock forecasts with honest uncertainty.

Gnosis forecasts a stock's price 1, 3, 6 or 12 months ahead from its own price history. Every forecast comes with a 90% price range, the probability the price goes up, and a confidence figure that states exactly what it measures. A live dashboard, watchlist and news-sentiment analysis sit on top.

> **Not financial advice.** Forecasts are statistical estimates from past prices. They do not know about earnings, news events or anything else that has not yet shown up in the price.

**Stack:** FastAPI (Python 3.11) · Next.js 16 / React 19 · Tailwind CSS · Yahoo Finance data via `yfinance` · NewsAPI + VADER sentiment

---

## Features

- **Forecasts for any Yahoo Finance ticker**: US stocks (`AAPL`), Indian NSE stocks (`RELIANCE.NS`), indices (`^GSPC`) and more
- **Uncertainty up front**: expected price, 90% range, P(up) and annualized volatility on every forecast
- **Live dashboard**: featured forecasts, session stats, and new predictions pushed over WebSocket
- **Watchlist**: saved in your browser, with prices that refresh every 30 seconds
- **News sentiment**: recent headlines scored with VADER and combined with the forecast in `/analysis`
- **Backtest page**: see how the model would have done on any ticker's real history, compared with a no-skill baseline
- **Prices in the right currency**: ₹ for NSE stocks, $ for US stocks, and so on
- **Optional AI investment suggestions** via OpenAI (needs an API key)

## Quick start

You need **Python 3.11+** and **Node.js 20+**. Run the backend and frontend in two terminals.

### 1. Backend (port 8000)

```bash
cd backend
python -m venv venv

# Windows
venv\Scripts\activate
# macOS / Linux
source venv/bin/activate

pip install -r requirements.txt
cp .env.example .env        # then add your NEWS_API_KEY (optional)
uvicorn app.main:app --reload --port 8000
```

Interactive API docs: http://127.0.0.1:8000/docs

### 2. Frontend (port 3000)

```bash
cd frontend
npm install
cp .env.example .env.local
npm run dev
```

Open http://localhost:3000.

## Configuration

**`backend/.env`**

| Variable | Default | Purpose |
|---|---|---|
| `NEWS_API_KEY` | none | Headlines for sentiment ([newsapi.org](https://newsapi.org)). Without it, sentiment is reported as neutral. |
| `OPENAI_API_KEY` | none | Enables `POST /api/v1/investment/ai-recommend`. Without it, that endpoint returns 503. |
| `OPENAI_MODEL` | `gpt-4o-mini` | Model used for investment suggestions |
| `CORS_ORIGINS` | `http://localhost:3000,http://127.0.0.1:3000` | Comma-separated allowed origins |
| `FEATURED_TICKERS` | `AAPL,NVDA,TSLA,MSFT` | Tickers shown on the dashboard and insights pages |

**`frontend/.env.local`**

| Variable | Default | Purpose |
|---|---|---|
| `NEXT_PUBLIC_API_URL` | `http://127.0.0.1:8000` | Backend URL used by the browser (and for the WebSocket) |
| `API_URL` | value of `NEXT_PUBLIC_API_URL` | Backend URL used by Next.js server code |

## How the forecast works

The model is a drift-and-volatility (geometric Brownian motion) model fitted to the last year (~252 trading days) of daily log returns. It lives in `backend/app/services/predictor.py`.

- **Drift (μ)** is the mean daily log return, shrunk by half toward zero, because past average returns are a noisy guide to future ones.
- **Volatility (σ)** is the standard deviation of daily log returns.
- For a horizon of *h* trading days (21 per month):
  - expected price = P₀ · e^(μh)
  - 90% range = P₀ · e^(μh ± 1.645 σ√h)
  - P(up) = Φ(μh / σ√h)

**Signals**

| Signal | When | Confidence means |
|---|---|---|
| BUY | expected change ≥ +2% and P(up) ≥ 55% | P(price rises) |
| SELL | expected change ≤ −2% and P(up) ≤ 45% | P(price falls) |
| HOLD | otherwise | P(price stays within its typical range) |

For HOLD, the "typical range" scales with the stock's volatility: it is ±0.674σ√h, the middle 50% of usual moves for that horizon (for example, about ±5% for AAPL or ±11% for NVDA over one month). Every response includes a `confidence_basis` field, such as `"P(stays within ±7.0%)"`, so the number is never ambiguous.

This model is deliberately simple and transparent. It does not use fundamentals, news or market regime, so treat it as a baseline, not an oracle.

## API

All routes are under `http://127.0.0.1:8000`.

| Method | Route | Description |
|---|---|---|
| GET | `/health` | Liveness check |
| GET | `/api/v1/prediction/{ticker}?months=1` | Forecast one ticker (`months`: 1, 3, 6 or 12). Counts toward session stats and is broadcast over WebSocket. |
| GET | `/api/v1/prediction/latest?months=3` | Forecasts for the featured tickers (not counted in stats) |
| GET | `/api/v1/prediction/stats` | Predictions served this session, average confidence, signal counts, recent activity |
| GET | `/api/v1/prediction/chart/{ticker}?days=60` | Daily closing prices |
| GET | `/api/v1/market/quote/{symbol}` | Live price, previous close and day change |
| GET | `/api/v1/sentiment/{ticker}` | VADER sentiment over recent headlines |
| GET | `/api/v1/analysis/{ticker}?months=1` | Forecast combined with sentiment: BUY or SELL only when both agree |
| GET | `/api/v1/backtest/{ticker}?months=1` | Walk-forward backtest on up to 10 years of history: direction and signal accuracy vs a no-skill baseline, 90% range coverage, confidence calibration (cached 1 hour) |
| POST | `/api/v1/investment/ai-recommend` | AI allocation suggestion (needs `OPENAI_API_KEY`) |
| WS | `/ws/live` | Pushes `{"type": "new_prediction", "data": ...}` events |

Example forecast response:

```json
{
  "ticker": "AAPL",
  "current_price": 345.67,
  "predicted_price": 356.28,
  "price_range": { "low": 289.11, "high": 439.06, "interval": 0.9 },
  "percent_change": 3.07,
  "prob_up": 0.594,
  "signal": "BUY",
  "confidence": 0.594,
  "confidence_basis": "P(price rises)",
  "annualized_volatility": 25.4,
  "months": 3,
  "as_of": "2026-12-24",
  "model": "drift-volatility (GBM)"
}
```

## Model research

`backend/ml/` holds a leakage-free test harness for prediction ideas: walk-forward training, point-in-time features, rules fixed before running, and sealed holdouts. Four experiments so far, using price data and free earnings-surprise data, found no model that beats a fair baseline on unseen data. See [backend/ml/README.md](backend/ml/README.md) for results and caveats.

## Tests

The backend tests run offline: price and news fetches are replaced with synthetic data.

```bash
cd backend
pytest tests
```

## Project structure

```
backend/
  app/
    main.py              FastAPI app, CORS, routers, WebSocket
    core/                settings, TTL cache, ticker validation
    api/v1/              prediction, market, sentiment, analysis, investment routes
    services/            predictor, news, sentiment, stats, websocket manager
  tests/                 offline API and model tests
  ml/                    model research harness and results (see ml/README.md)
  train_model.py, test_app.py, ...   legacy random-forest experiment (not used by the app)
frontend/
  app/                   Next.js routes: landing page, (dashboard)/*, api/* proxies
  components/            dashboard, predictions, watchlist, insights, landing, ui (shadcn)
  hooks/useLivePrice.ts  polling live-quote hook
  lib/                   API client and types, localStorage watchlist
```

## Limitations

- Session stats are kept in memory and reset when the backend restarts.
- The watchlist is stored in the browser's localStorage, so it is per browser and per device, and there are no user accounts.
- Price data comes from Yahoo Finance through `yfinance`, which is unofficial and can be rate-limited or change without notice. Prices are cached for 10 minutes and quotes for 20 seconds.
- NewsAPI's free plan limits request volume. Headlines are cached for 15 minutes.
