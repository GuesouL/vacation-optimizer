"""A small in-memory rate limit for public endpoints (today: POST /try/search).

Why in memory and not in the database: the API runs as one server process on Render,
and a counter in RAM costs nothing per request. If we ever run several servers, each
would count on its own, so the limits would loosen; that's the moment to move this to
Redis or Postgres.

Two buckets, like a shop with a per-customer limit and a fire-code limit for the room:
- per visitor (by IP address): stops one script from hammering the search
- everyone together: a ceiling that holds even if someone fakes many addresses
"""

import os
import threading
import time
from collections import deque

from fastapi import HTTPException, Request

WINDOW = 60.0  # seconds


class SlidingWindow:
    """Remembers when each recent hit happened and refuses once a key has `limit` in the window."""

    def __init__(self) -> None:
        self._hits: dict[str, deque[float]] = {}
        self._lock = threading.Lock()  # FastAPI runs plain `def` routes on several threads

    def allow(self, key: str, limit: int, now: float | None = None) -> bool:
        now = time.monotonic() if now is None else now
        with self._lock:
            hits = self._hits.setdefault(key, deque())
            while hits and hits[0] <= now - WINDOW:
                hits.popleft()
            if len(hits) >= limit:
                return False
            hits.append(now)
            if len(self._hits) > 10_000:  # forget idle visitors so memory can't grow forever
                for idle in [k for k, v in self._hits.items() if not v or v[-1] <= now - WINDOW]:
                    del self._hits[idle]
            return True

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


trial_hits = SlidingWindow()


def _limit(name: str, default: int) -> int:
    try:
        return int(os.environ.get(name, default))
    except ValueError:
        return default


def client_ip(request: Request) -> str:
    """Render's proxy puts the visitor's address first in X-Forwarded-For. A visitor can
    fake that header, which is why the shared ceiling exists too."""
    forwarded = request.headers.get("x-forwarded-for", "")
    first = forwarded.split(",")[0].strip()
    return first or (request.client.host if request.client else "unknown")


def limit_trial(request: Request) -> None:
    """FastAPI dependency for /try/search: 429 when a visitor or everyone is over the limit."""
    too_many = HTTPException(429, "Lots of searches right now. Wait a minute and try again.")
    if not trial_hits.allow("*", _limit("TRY_PER_MINUTE_TOTAL", 600)):
        raise too_many
    if not trial_hits.allow(client_ip(request), _limit("TRY_PER_MINUTE_PER_IP", 20)):
        raise too_many
