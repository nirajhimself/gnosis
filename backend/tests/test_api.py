"""API tests that run offline: yfinance and NewsAPI are replaced with fakes."""

import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from app.api.v1 import analysis as analysis_mod
from app.services import predictor
from app.services.predictor import forecast_from_history
from app.services.sentiment import analyze_sentiment


def make_history(daily_drift: float, vol: float = 0.01, n: int = 400, seed: int = 0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    log_prices = np.log(100) + np.cumsum(daily_drift + vol * rng.standard_normal(n))
    dates = pd.bdate_range(end="2026-12-24", periods=n)
    return pd.DataFrame({"Date": dates, "Close": np.exp(log_prices)})


@pytest.fixture
def client(monkeypatch):
    histories = {"UP": make_history(0.004), "DOWN": make_history(-0.004), "FLAT": make_history(0.0, vol=0.02)}
    monkeypatch.setattr(predictor, "fetch_historical_prices", lambda t, period="2y": histories.get(t))
    monkeypatch.setattr(analysis_mod, "fetch_news", lambda t: ["Company posts record profits, strong growth"])

    from app.main import app
    return TestClient(app)


def test_app_starts_and_health(client):
    assert client.get("/health").json()["status"] == "live"


def test_forecast_signals_follow_trend():
    assert forecast_from_history("UP", make_history(0.004), 3)["signal"] == "BUY"
    assert forecast_from_history("DOWN", make_history(-0.004), 3)["signal"] == "SELL"
    assert forecast_from_history("FLAT", make_history(0.0, vol=0.02), 1)["signal"] == "HOLD"


def test_forecast_band_and_confidence_are_sane():
    r = forecast_from_history("UP", make_history(0.002), 6)
    assert r["price_range"]["low"] < r["predicted_price"] < r["price_range"]["high"]
    assert 0 <= r["confidence"] <= 1 and 0 <= r["prob_up"] <= 1


def test_uncertainty_grows_with_horizon():
    df = make_history(0.001)
    width = lambda m: (lambda r: r["price_range"]["high"] - r["price_range"]["low"])(forecast_from_history("X", df, m))
    assert width(1) < width(3) < width(12)


def test_prediction_endpoint_and_stats(client):
    r = client.get("/api/v1/prediction/up?months=3")
    assert r.status_code == 200 and r.json()["ticker"] == "UP"
    stats = client.get("/api/v1/prediction/stats").json()
    assert stats["total_predictions"] >= 1 and stats["recent_activity"][0]["ticker"] == "UP"


def test_prediction_validation(client):
    assert client.get("/api/v1/prediction/UP?months=2").status_code == 400
    assert client.get("/api/v1/prediction/NOPE").status_code == 404
    assert client.get("/api/v1/prediction/bad$ticker").status_code == 400


def test_analysis_combines_forecast_and_sentiment(client):
    body = client.get("/api/v1/analysis/UP?months=3").json()
    assert body["forecast_signal"] == "BUY" and body["sentiment"]["compound"] > 0
    assert body["signal"] == "BUY"


def test_sentiment_is_deterministic_and_directional():
    pos = analyze_sentiment(["Shares soar after excellent earnings beat"])
    neg = analyze_sentiment(["Stock crashes amid fraud scandal and terrible losses"])
    assert pos["compound"] > 0 > neg["compound"]
    assert analyze_sentiment(["Shares soar after excellent earnings beat"]) == pos
    assert analyze_sentiment([])["headlines_analyzed"] == 0


def test_investment_without_key_returns_503(client, monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    r = client.post("/api/v1/investment/ai-recommend",
                    json={"amount": 50000, "duration": "1_year", "risk_level": "low", "goal": "capital_safety"})
    assert r.status_code == 503


def trendless_history(vol: float, n: int = 400) -> pd.DataFrame:
    rng = np.random.default_rng(1)
    r = vol * rng.standard_normal(n)
    r -= r.mean()  # exactly zero sample drift
    return pd.DataFrame({"Date": pd.bdate_range(end="2026-12-24", periods=n),
                         "Close": 100 * np.exp(np.cumsum(r))})


def test_hold_confidence_is_meaningful():
    # Volatile, trendless stock: HOLD confidence should be near 50%, not single digits
    for months in (1, 3, 12):
        r = forecast_from_history("FLAT", trendless_history(0.03), months)
        assert r["signal"] == "HOLD"
        assert 0.4 <= r["confidence"] <= 0.5
        assert r["confidence_basis"].startswith("P(stays within")


def test_hold_band_scales_with_volatility():
    calm = forecast_from_history("A", trendless_history(0.005), 1)["hold_band_pct"]
    wild = forecast_from_history("B", trendless_history(0.03), 1)["hold_band_pct"]
    assert wild > 4 * calm


# ---------------- backtest ----------------
from app.services.backtest import backtest_history


def gbm_history(daily_drift: float, vol: float, n: int, seed: int) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    closes = 100 * np.exp(np.cumsum(daily_drift + vol * rng.standard_normal(n)))
    return pd.DataFrame({"Date": pd.bdate_range(end="2026-12-24", periods=n), "Close": closes})


def test_backtest_random_walk_has_no_edge_and_honest_range():
    r = backtest_history("RW", gbm_history(0.0, 0.015, 2500, seed=7), 1)
    assert r["forecasts"] > 300
    assert 40 <= r["direction_accuracy"] <= 60          # no skill on pure noise
    assert 80 <= r["range_coverage"] <= 97              # 90% range is roughly honest
    assert r["baseline_accuracy"] >= 50


def test_backtest_finds_a_real_trend():
    r = backtest_history("TREND", gbm_history(0.003, 0.01, 2000, seed=3), 1)
    assert r["direction_accuracy"] > 80 and r["signals"]["BUY"]["count"] > 0


def test_trailing_window_matches_full_history():
    df = gbm_history(0.001, 0.02, 800, seed=5)
    full = forecast_from_history("X", df, 3)
    window = forecast_from_history("X", df.iloc[-253:], 3)
    assert full["predicted_price"] == window["predicted_price"] and full["confidence"] == window["confidence"]


def test_backtest_endpoint_and_currency(client, monkeypatch):
    from app.services import backtest as bt
    df = gbm_history(0.0005, 0.015, 1500, seed=1)
    df.attrs["currency"] = "INR"
    monkeypatch.setattr(bt, "fetch_historical_prices", lambda t, period="10y": df if t == "RVNL.NS" else None)
    bt.run_backtest.cache_clear()
    r = client.get("/api/v1/backtest/rvnl.ns?months=1")
    assert r.status_code == 200 and r.json()["currency"] == "INR"
    assert client.get("/api/v1/backtest/NOPE").status_code == 404
    assert client.get("/api/v1/backtest/RVNL.NS?months=2").status_code == 400
    assert forecast_from_history("RVNL.NS", df, 1)["currency"] == "INR"
