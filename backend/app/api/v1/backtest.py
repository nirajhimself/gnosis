from fastapi import APIRouter, HTTPException, Query
from fastapi.concurrency import run_in_threadpool

from app.core.validation import normalize_ticker
from app.services.backtest import run_backtest

router = APIRouter(prefix="/backtest", tags=["Backtest"])


@router.get("/{ticker}")
async def backtest(ticker: str, months: int = Query(1, description="Horizon in months (1, 3, 6, 12)")):
    """Walk-forward test of the forecaster on up to 10 years of history. Cached for 1 hour."""
    ticker = normalize_ticker(ticker)
    if months not in (1, 3, 6, 12):
        raise HTTPException(status_code=400, detail="months must be one of: 1, 3, 6, 12")
    result = await run_in_threadpool(run_backtest, ticker, months)
    if result is None:
        raise HTTPException(status_code=404, detail=f"Not enough price history to backtest {ticker}")
    return result
