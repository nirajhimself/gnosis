def prepare_features(df, sentiment):
    return df[["rsi", "sma_20", "macd"]].assign(sentiment=sentiment)
