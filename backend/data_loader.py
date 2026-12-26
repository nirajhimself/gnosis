import yfinance as yf

def load_stock_data(ticker, period="5y"):
    return yf.download(ticker, period=period, interval="1d")
