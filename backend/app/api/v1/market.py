import logging

import yfinance as yf
from fastapi import APIRouter, HTTPException

from app.core.cache import ttl_cache
from app.core.validation import normalize_ticker

log = logging.getLogger(__name__)
router = APIRouter(prefix="/market", tags=["Market"])


@ttl_cache(seconds=20, maxsize=512)
def _quote(symbol: str) -> dict | None:
    try:
        info = yf.Ticker(symbol).fast_info
        price = info.get("lastPrice")
        prev = info.get("previousClose")
        currency = info.get("currency")
    except Exception as e:
        log.warning("Quote fetch failed for %s: %s", symbol, e)
        return None

    if price is None:
        return None

    price = float(price)
    quote = {"symbol": symbol, "price": round(price, 2), "currency": currency}
    if prev:
        prev = float(prev)
        quote["previous_close"] = round(prev, 2)
        quote["change"] = round(price - prev, 2)
        quote["change_percent"] = round((price / prev - 1) * 100, 2)
    return quote


@router.get("/quote/{symbol}")
def get_live_price(symbol: str):
    symbol = normalize_ticker(symbol)
    quote = _quote(symbol)
    if quote is None:
        raise HTTPException(status_code=404, detail=f"No live price for {symbol}")
    return quote
