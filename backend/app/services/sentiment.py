"""Headline sentiment using VADER (lexicon-based, no model download needed)."""

import logging

log = logging.getLogger(__name__)

try:
    from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

    _analyzer = SentimentIntensityAnalyzer()
except ImportError:  # pragma: no cover - dependency missing
    _analyzer = None
    log.warning("vaderSentiment not installed; sentiment will be reported as neutral")


def _label(compound: float) -> str:
    if compound >= 0.05:
        return "positive"
    if compound <= -0.05:
        return "negative"
    return "neutral"


def analyze_sentiment(headlines: list[str]) -> dict:
    if not headlines or _analyzer is None:
        return {
            "compound": 0.0,
            "label": "neutral",
            "scores": {"positive": 0.0, "neutral": 1.0, "negative": 0.0},
            "headlines_analyzed": 0,
        }

    scores = [_analyzer.polarity_scores(h) for h in headlines]
    n = len(scores)
    avg = {k: sum(s[k] for s in scores) / n for k in ("pos", "neu", "neg", "compound")}

    return {
        "compound": round(avg["compound"], 4),
        "label": _label(avg["compound"]),
        "scores": {
            "positive": round(avg["pos"], 4),
            "neutral": round(avg["neu"], 4),
            "negative": round(avg["neg"], 4),
        },
        "headlines_analyzed": n,
    }
