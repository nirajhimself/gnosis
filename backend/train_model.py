import yfinance as yf
import pandas as pd
import numpy as np
import ta

from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error

import joblib
import warnings
warnings.filterwarnings("ignore")

# ======================================
# CONFIG
# ======================================
TICKER = "AAPL"
PERIOD = "5y"
INTERVAL = "1d"
MODEL_PATH = "model.pkl"

# ======================================
# 1. DOWNLOAD DATA
# ======================================
print("Downloading data...")
df = yf.download(TICKER, period=PERIOD, interval=INTERVAL)

if df.empty:
    raise ValueError("No data downloaded from yfinance")

# ======================================
# 2. FORCE CLOSE TO BE 1D SERIES (CRITICAL)
# ======================================
close_col = df["Close"]

# If Close is DataFrame (n,1) → convert to Series
if isinstance(close_col, pd.DataFrame):
    close_col = close_col.iloc[:, 0]

# Hard enforce 1D
close_col = pd.Series(
    close_col.values.flatten(),
    index=close_col.index
)

# ======================================
# 3. BASIC FEATURES
# ======================================
df["return"] = close_col.pct_change()
df["ma_5"] = close_col.rolling(5).mean()
df["ma_10"] = close_col.rolling(10).mean()
df["volatility"] = close_col.rolling(5).std()

# ======================================
# 4. ADVANCED TECHNICAL INDICATORS
# ======================================
df["rsi"] = ta.momentum.RSIIndicator(close_col).rsi()
df["macd"] = ta.trend.MACD(close_col).macd()

bb = ta.volatility.BollingerBands(close_col)
df["bb_high"] = bb.bollinger_hband()
df["bb_low"] = bb.bollinger_lband()

# ======================================
# 5. TARGET (NEXT DAY CLOSE)
# ======================================
df["target"] = close_col.shift(-1)

# Remove NaNs created by indicators & shift
df = df.dropna()

# ======================================
# 6. FEATURES & LABELS
# ======================================
FEATURE_COLUMNS = [
    "return",
    "ma_5",
    "ma_10",
    "volatility",
    "rsi",
    "macd",
    "bb_high",
    "bb_low",
]

X = df[FEATURE_COLUMNS]
y = df["target"]   # MUST be Series (1D)

# ======================================
# 7. SAFETY CHECKS (IMPORTANT)
# ======================================
print("X shape:", X.shape)
print("y type:", type(y))
print("y shape:", y.shape)

# ======================================
# 8. TRAIN / TEST SPLIT
# ======================================
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, shuffle=False
)

# ======================================
# 9. TRAIN MODEL
# ======================================
print("Training model...")
model = RandomForestRegressor(
    n_estimators=300,
    random_state=42,
    n_jobs=-1
)

model.fit(X_train, y_train)

# ======================================
# 10. EVALUATION
# ======================================
preds = model.predict(X_test)
mae = mean_absolute_error(y_test, preds)

print("Model trained successfully")
print("Mean Absolute Error:", round(mae, 2))

# ======================================
# 11. SAVE MODEL
# ======================================
joblib.dump(model, MODEL_PATH)
print("Model saved as model.pkl")

# ======================================
# 12. FEATURE ORDER (IMPORTANT)
# ======================================
print("\nFEATURE ORDER (DO NOT CHANGE):")
for i, col in enumerate(FEATURE_COLUMNS, start=1):
    print(f"{i}. {col}")
