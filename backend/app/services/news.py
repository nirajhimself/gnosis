import logging

import requests

from app.core.cache import ttl_cache
from app.core.config import settings

log = logging.getLogger(__name__)

NEWS_URL = "https://newsapi.org/v2/everything"


@ttl_cache(seconds=900)
def _fetch(ticker: str, limit: int) -> tuple[str, ...] | None:
    key = settings.NEWS_API_KEY
    if not key:
        log.warning("NEWS_API_KEY not set; skipping news fetch")
        return None

    params = {
        "q": ticker,
        "language": "en",
        "sortBy": "publishedAt",
        "pageSize": limit,
        "apiKey": key,
    }
    try:
        response = requests.get(NEWS_URL, params=params, timeout=10)
        data = response.json()
    except Exception as e:
        log.warning("News fetch failed for %s: %s", ticker, e)
        return None

    if response.status_code != 200 or data.get("status") != "ok":
        log.warning("NewsAPI error for %s: %s", ticker, data.get("message", data))
        return None

    return tuple(a["title"] for a in data.get("articles") or [] if a.get("title"))


def fetch_news(ticker: str, limit: int = 10) -> list[str]:
    """Latest headlines mentioning the ticker. Cached for 15 minutes."""
    return list(_fetch(ticker.upper(), limit) or [])
