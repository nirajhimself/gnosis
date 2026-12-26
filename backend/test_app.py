from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import yfinance as yf
import joblib
import pandas as pd
import ta
import os
import numpy as np

# -------------------------------------------------
# APP INIT
# -------------------------------------------------
app = FastAPI(title="GNOSIS Backend")

# -------------------------------------------------
# CORS
# -------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

print("### LOADED test_app.py ###")

# -------------------------------------------------
# LOAD TRAINED MODEL
# -------------------------------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(BASE_DIR, "model.pkl")

try:
    model = joblib.load(MODEL_PATH)
    print("✅ model.pkl loaded successfully")
except Exception as e:
    print("❌ Failed to load model.pkl:", e)
    model = None

# -------------------------------------------------
# ROOT
# -------------------------------------------------
@app.get("/")
def root():
    return {"status": "GNOSIS backend running"}

# -------------------------------------------------
# PREDICTION API
# -------------------------------------------------
@app.get("/api/v1/prediction/{ticker}")
def get_prediction(ticker: str):
    try:
        if model is None:
            return {"error": "ML model not loaded"}

        ticker = ticker.upper()
        NSE_TICKERS = {"RELIANCE", "RVNL", "TCS", "INFY", "HDFCBANK", "SBIN"}
        if ticker in NSE_TICKERS:
            ticker += ".NS"

        # -----------------------------------------
        # DOWNLOAD DATA
        # -----------------------------------------
        df = yf.download(ticker, period="120d", interval="1d")

        if df.empty or len(df) < 30:
            return {"error": "Not enough data for prediction"}

        # -----------------------------------------
        # FORCE Close TO BE 1D SERIES
        # -----------------------------------------
        close_col = df["Close"]
        if isinstance(close_col, pd.DataFrame):
            close_col = close_col.iloc[:, 0]

        close_col = pd.Series(
            close_col.values.flatten(),
            index=close_col.index
        )

        # -----------------------------------------
        # FEATURE ENGINEERING
        # -----------------------------------------
        df["return"] = close_col.pct_change()
        df["ma_5"] = close_col.rolling(5).mean()
        df["ma_10"] = close_col.rolling(10).mean()
        df["volatility"] = close_col.rolling(5).std()

        df["rsi"] = ta.momentum.RSIIndicator(close_col).rsi()
        df["macd"] = ta.trend.MACD(close_col).macd()

        bb = ta.volatility.BollingerBands(close_col)
        df["bb_high"] = bb.bollinger_hband()
        df["bb_low"] = bb.bollinger_lband()

        df = df.dropna()

        # -----------------------------------------
        # PREPARE MODEL INPUT
        # -----------------------------------------
        latest = df.iloc[-1]

        FEATURES = [
            "return",
            "ma_5",
            "ma_10",
            "volatility",
            "rsi",
            "macd",
            "bb_high",
            "bb_low",
        ]

        X_latest = np.array([[
            float(latest[f].iloc[0]) if isinstance(latest[f], pd.Series)
            else float(latest[f])
            for f in FEATURES
        ]])

        # -----------------------------------------
        # PREDICT
        # -----------------------------------------
        predicted_price = float(model.predict(X_latest)[0])

        # -----------------------------------------
        # REAL-TIME PRICE (Yahoo)
        # -----------------------------------------
        yt = yf.Ticker(ticker)
        price_type = "live_market_price"

        try:
            current_price = float(yt.fast_info["last_price"])
        except Exception:
            try:
                current_price = float(yt.info["regularMarketPrice"])
            except Exception:
                current_price = float(close_col.iloc[-1])
                price_type = "last_close_fallback"

        # -----------------------------------------
        # MARKET STATUS (✅ PART 3 FIXED)
        # -----------------------------------------
        try:
            market_open = yt.fast_info["market_state"] == "REGULAR"
        except Exception:
            market_open = False

        # -----------------------------------------
        # % UPSIDE / DOWNSIDE
        # -----------------------------------------
        percent_change = ((predicted_price - current_price) / current_price) * 100

        # -----------------------------------------
        # BUY / HOLD / SELL SIGNAL
        # -----------------------------------------
        if percent_change >= 3:
            signal = "BUY"
        elif percent_change <= -3:
            signal = "SELL"
        else:
            signal = "HOLD"

        # -----------------------------------------
        # RESPONSE
        # -----------------------------------------
        return {
            "ticker": ticker.replace(".NS", ""),
            "current_price": round(current_price, 2),
            "price_type": price_type,
            "predicted_price": round(predicted_price, 2),
            "prediction_horizon": "next_trading_day",
            "percent_change": round(percent_change, 2),
            "signal": signal,
            "market_open": market_open,
            "confidence": 0.7,
        }

    except Exception as e:
        return {"error": str(e)}
