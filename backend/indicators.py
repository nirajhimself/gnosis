import ta

def add_indicators(df):
    df["rsi"] = ta.momentum.RSIIndicator(df["Close"]).rsi()
    df["sma_20"] = ta.trend.SMAIndicator(df["Close"], 20).sma_indicator()
    df["macd"] = ta.trend.MACD(df["Close"]).macd()
    return df.dropna()
