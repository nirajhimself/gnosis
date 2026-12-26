import threading
import time
from functools import wraps


def ttl_cache(seconds: float, maxsize: int = 256):
    """Small thread-safe TTL cache for expensive network calls (yfinance, NewsAPI).

    Only non-None results are cached, so transient failures are retried.
    """

    def decorator(fn):
        store: dict = {}
        lock = threading.Lock()

        @wraps(fn)
        def wrapper(*args, **kwargs):
            key = (args, tuple(sorted(kwargs.items())))
            now = time.monotonic()
            with lock:
                hit = store.get(key)
                if hit and now - hit[0] < seconds:
                    return hit[1]
            value = fn(*args, **kwargs)
            if value is not None:
                with lock:
                    if len(store) >= maxsize:
                        store.pop(min(store, key=lambda k: store[k][0]))
                    store[key] = (now, value)
            return value

        wrapper.cache_clear = lambda: store.clear()
        return wrapper

    return decorator
