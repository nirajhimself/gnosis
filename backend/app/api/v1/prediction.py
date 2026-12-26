from concurrent.futures import ThreadPoolExecutor

from fastapi import APIRouter, HTTPException, Query
from fastapi.concurrency import run_in_threadpool

from app.core.config import settings
from app.core.validation import normalize_ticker
from app.services.predictor import fetch_historical_prices, forecast_price
from app.services.stats_service import add_prediction, get_stats
from app.services.websocket_manager import manager

router = APIRouter(prefix="/prediction", tags=["Prediction"])

ALLOWED_MONTHS = (1, 3, 6, 12)


@router.get("/stats")
def stats():
    return get_stats()


@router.get("/latest")
def latest(months: int = Query(3, description="Horizon in months (1, 3, 6, 12)")):
    """Forecasts for the featured tickers. Does not count toward /stats."""
    if months not in ALLOWED_MONTHS:
        raise HTTPException(status_code=400, detail="months must be one of: 1, 3, 6, 12")

    tickers = settings.FEATURED_TICKERS
    with ThreadPoolExecutor(max_workers=min(8, len(tickers) or 1)) as pool:
        results = list(pool.map(lambda t: forecast_price(t, months), tickers))
    return [r for r in results if r is not None]


@router.get("/chart/{ticker}")
def get_chart_data(ticker: str, days: int = Query(60, ge=5, le=500)):
    ticker = normalize_ticker(ticker)
    df = fetch_historical_prices(ticker)
    if df is None:
        raise HTTPException(status_code=404, detail=f"No price data for {ticker}")

    candles = [
        {"time": d.strftime("%Y-%m-%d"), "value": round(float(c), 2)}
        for d, c in zip(df["Date"].tail(days), df["Close"].tail(days))
    ]
    return {"ticker": ticker, "candles": candles}


# MUST stay last: catches any /prediction/{ticker}
@router.get("/{ticker}")
async def get_prediction(
    ticker: str,
    months: int = Query(1, description="Prediction horizon in months (1, 3, 6, 12)"),
):
    ticker = normalize_ticker(ticker)
    if months not in ALLOWED_MONTHS:
        raise HTTPException(status_code=400, detail="months must be one of: 1, 3, 6, 12")

    result = await run_in_threadpool(forecast_price, ticker, months)
    if result is None:
        raise HTTPException(status_code=404, detail=f"Not enough price data for {ticker}")

    add_prediction(result)
    await manager.broadcast({"type": "new_prediction", "data": result})
    return result
