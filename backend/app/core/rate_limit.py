"""Small in-memory sliding-window rate limiter.

Good enough for a single API instance. For several API replicas, move the
counters to Redis (documented in README "Deployment").
"""

from __future__ import annotations

import math
import threading
import time
from collections import defaultdict, deque

from app.core.errors import AppError


class RateLimiter:
    def __init__(self) -> None:
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def check(self, key: str, limit: int, window_seconds: int) -> None:
        if limit <= 0:
            return
        now = time.monotonic()
        with self._lock:
            hits = self._hits[key]
            while hits and hits[0] <= now - window_seconds:
                hits.popleft()
            if len(hits) >= limit:
                retry = max(1, math.ceil(hits[0] + window_seconds - now))
                raise AppError(
                    "rate_limited",
                    f"Too many requests. Please try again in about {retry} seconds.",
                    429,
                    {"retry_after_seconds": retry},
                )
            hits.append(now)

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


limiter = RateLimiter()
