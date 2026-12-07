"""Tiny in-memory rate limiter for the feedback endpoints.

Keeps only a salted hash of the caller key, in memory, for the length of the window. Nothing is
written to disk. With several server processes each keeps its own count, which is fine for abuse
control at this scale.
"""

from __future__ import annotations

import hashlib
import os
import threading
import time
from collections import defaultdict, deque
from collections.abc import Callable


class RateLimiter:
    def __init__(self, limit: int = 20, window_seconds: float = 60.0, clock: Callable[[], float] = time.monotonic):
        self.limit = limit
        self.window = window_seconds
        self._clock = clock
        self._salt = os.urandom(16)
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def _key(self, who: str) -> str:
        return hashlib.sha256(self._salt + who.encode("utf-8")).hexdigest()[:16]

    def allow(self, who: str) -> bool:
        now = self._clock()
        key = self._key(who)
        with self._lock:
            q = self._hits[key]
            while q and now - q[0] > self.window:
                q.popleft()
            if len(q) >= self.limit:
                return False
            q.append(now)
            if len(self._hits) > 5000:  # drop idle callers so memory stays bounded
                for k in [k for k, v in self._hits.items() if not v or now - v[-1] > self.window]:
                    del self._hits[k]
            return True
