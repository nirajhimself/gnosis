from typing import Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from app.core.validation import normalize_ticker
from app.services.news import fetch_news
from app.services.predictor import forecast_price
from app.services.sentiment import analyze_sentiment

router = APIRouter(prefix="/analysis", tags=["Analysis"])

SENTIMENT_THRESHOLD = 0.15


class SentimentSchema(BaseModel):
    compound: float
    label: str
    headlines_analyzed: int


class AnalysisResponse(BaseModel):
    ticker: str
    sentiment: SentimentSchema
    current_price: Optional[float] = None
    predicted_price: Optional[float] = None
    percent_change: Optional[float] = None
    forecast_signal: Optional[str] = None
    signal: str
    warning: Optional[str] = None


@router.get("/{ticker}", response_model=AnalysisResponse)
def analyze_stock(ticker: str, months: int = Query(1)):
    """Combines the price forecast with news sentiment.

    BUY/SELL only when both agree; otherwise HOLD.
    """
    ticker = normalize_ticker(ticker)
    if months not in (1, 3, 6, 12):
        raise HTTPException(status_code=400, detail="months must be one of: 1, 3, 6, 12")

    sentiment = SentimentSchema(**analyze_sentiment(fetch_news(ticker)))
    prediction = forecast_price(ticker, months)

    if prediction is None:
        return AnalysisResponse(
            ticker=ticker, sentiment=sentiment, signal="HOLD",
            warning="Price forecast unavailable",
        )

    fsig = prediction["signal"]
    if fsig == "BUY" and sentiment.compound > SENTIMENT_THRESHOLD:
        signal = "BUY"
    elif fsig == "SELL" and sentiment.compound < -SENTIMENT_THRESHOLD:
        signal = "SELL"
    else:
        signal = "HOLD"

    return AnalysisResponse(
        ticker=ticker,
        sentiment=sentiment,
        current_price=prediction["current_price"],
        predicted_price=prediction["predicted_price"],
        percent_change=prediction["percent_change"],
        forecast_signal=fsig,
        signal=signal,
        warning=None if sentiment.headlines_analyzed else "No news available; sentiment is neutral",
    )
