import re

from fastapi import HTTPException

_TICKER_RE = re.compile(r"^[A-Z0-9^][A-Z0-9.\-=]{0,14}$")


def normalize_ticker(raw: str) -> str:
    """Upper-case and validate a ticker symbol (e.g. AAPL, BRK-B, RELIANCE.NS, ^GSPC)."""
    ticker = (raw or "").strip().upper()
    if not _TICKER_RE.match(ticker):
        raise HTTPException(status_code=400, detail=f"Invalid ticker symbol: {raw!r}")
    return ticker
