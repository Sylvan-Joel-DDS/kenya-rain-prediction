"""Keeps every live town's forecast fresh in the background.

Why: the free weather source limits requests per server address, and a shared host can be turned away
(HTTP 429) even when this app asks for very little. Asking on a slow schedule, one town at a time, and
backing off after a failure uses a few dozen requests a day, and users are answered from what is saved.
"""

from __future__ import annotations

import logging
import threading
import time
from collections.abc import Callable

from kenya_rain.service.forecast import ForecastService, TownNotLive, UpstreamUnavailable

log = logging.getLogger("kenya_rain.refresh")


class Refresher:
    def __init__(
        self,
        service: ForecastService,
        interval_seconds: float = 7200,
        spacing_seconds: float = 20,
        retry_min_seconds: float = 300,
        retry_max_seconds: float = 3600,
        clock: Callable[[], float] = time.time,
        sleep: Callable[[float], None] | None = None,
    ) -> None:
        self.service = service
        self.interval = interval_seconds
        self.spacing = spacing_seconds
        self.retry_min = retry_min_seconds
        self.retry_max = retry_max_seconds
        self._clock = clock
        self._stop = threading.Event()
        self._sleep = sleep or (lambda seconds: self._stop.wait(seconds))
        self._next_due: dict[str, float] = {}
        self._failures: dict[str, int] = {}
        self._thread: threading.Thread | None = None

    def _due_at(self, key: str) -> float:
        if key not in self._next_due:
            age = self.service.cache_age(key)
            now = self._clock()
            self._next_due[key] = now if age is None else now + max(0.0, self.interval - age)
        return self._next_due[key]

    def step(self) -> list[str]:
        """Refresh each town that is due, one at a time with a pause between. Returns towns refreshed."""
        done: list[str] = []
        asked = False
        for key in [k for k, t in self.service.towns.items() if t.is_live]:
            if self._due_at(key) > self._clock() or self._stop.is_set():
                continue
            if asked:
                self._sleep(self.spacing)  # never ask the source in a burst
            asked = True
            try:
                self.service.refresh(key)
            except UpstreamUnavailable as exc:
                n = self._failures[key] = self._failures.get(key, 0) + 1
                wait = min(self.retry_min * 2 ** (n - 1), self.retry_max)
                self._next_due[key] = self._clock() + wait
                log.warning("refresh failed for %s (try %d, next in %d s): %s", key, n, wait, exc)
            except TownNotLive:
                self._next_due[key] = self._clock() + self.interval
            else:
                self._failures.pop(key, None)
                self._next_due[key] = self._clock() + self.interval
                done.append(key)
        return done

    def start(self) -> None:
        if self._thread is not None:
            return
        self.service.serve_saved_first = True

        def loop() -> None:
            while not self._stop.is_set():
                try:
                    self.step()
                except Exception:  # the loop must outlive any one bad round
                    log.exception("refresh round failed")
                self._stop.wait(30)

        self._thread = threading.Thread(target=loop, name="forecast-refresher", daemon=True)
        self._thread.start()
        log.info("background refresh on: every %d s per town", self.interval)

    def stop(self) -> None:
        self._stop.set()
        self.service.serve_saved_first = False
