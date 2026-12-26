from fastapi import APIRouter

from app.core.validation import normalize_ticker
from app.services.news import fetch_news
from app.services.sentiment import analyze_sentiment

router = APIRouter(prefix="/sentiment", tags=["Sentiment"])


@router.get("/{ticker}")
def get_sentiment(ticker: str):
    ticker = normalize_ticker(ticker)
    headlines = fetch_news(ticker)
    return {"ticker": ticker, **analyze_sentiment(headlines), "headlines": headlines}
