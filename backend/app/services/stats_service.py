"""In-memory record of predictions served by this process (resets on restart)."""

import threading
from collections import Counter, deque
from datetime import datetime, timezone

_MAX = 1000
_predictions: deque = deque(maxlen=_MAX)
_lock = threading.Lock()


def add_prediction(prediction: dict) -> None:
    entry = {
        "ticker": prediction["ticker"],
        "signal": prediction["signal"],
        "confidence": prediction["confidence"],
        "months": prediction.get("months"),
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    with _lock:
        _predictions.append(entry)


def get_stats() -> dict:
    with _lock:
        items = list(_predictions)

    total = len(items)
    avg_confidence = round(sum(p["confidence"] for p in items) / total * 100, 2) if total else 0
    signals = Counter(p["signal"] for p in items)

    return {
        "total_predictions": total,
        "avg_confidence": avg_confidence,
        "signals": {s: signals.get(s, 0) for s in ("BUY", "SELL", "HOLD")},
        "recent_activity": items[-5:][::-1],
    }
