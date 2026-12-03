"""
rate_limit.py — Stop one user from calling an expensive endpoint too often.

A simple "sliding window": we remember when each user made each call, and
allow a new call only if they made fewer than `max_calls` in the last `per_seconds`.

Note: this lives in the server's memory. If the server restarts, the counts reset,
and if we run 2+ servers on AWS each keeps its own count. That's fine for now;
later we can move it to Redis so all servers share one count.
"""

import time
from collections import defaultdict, deque
from threading import Lock


class RateLimiter:
    def __init__(self, max_calls: int, per_seconds: float):
        self.max_calls = max_calls
        self.per_seconds = per_seconds
        # defaultdict(deque): every new user automatically gets an empty list of call times.
        self._calls: dict[int, deque[float]] = defaultdict(deque)
        self._lock = Lock()  # FastAPI may run requests in parallel threads; the lock keeps the counts safe

    def allow(self, user_id: int) -> bool:
        now = time.monotonic()  # A clock that never goes backwards (unlike the wall clock)
        with self._lock:
            calls = self._calls[user_id]
            # Forget calls older than the window.
            while calls and now - calls[0] > self.per_seconds:
                calls.popleft()
            if len(calls) >= self.max_calls:
                return False
            calls.append(now)
            return True

    def reset(self) -> None:
        """Used by tests to start fresh."""
        with self._lock:
            self._calls.clear()


class LoginThrottle:
    """
    Slows down password guessing. Counts FAILED logins per key (we use email + IP address).
    After `max_failures` failures within `window_seconds`, that key is blocked until the
    oldest failure is older than the window. A successful login clears the count.
    """

    def __init__(self, max_failures: int = 5, window_seconds: float = 15 * 60):
        self.max_failures = max_failures
        self.window = window_seconds
        self._failures: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def _trim(self, key: str, now: float) -> deque[float]:
        failures = self._failures[key]
        while failures and now - failures[0] > self.window:
            failures.popleft()
        return failures

    def is_blocked(self, key: str) -> bool:
        with self._lock:
            return len(self._trim(key, time.monotonic())) >= self.max_failures

    def record_failure(self, key: str) -> None:
        with self._lock:
            self._trim(key, time.monotonic()).append(time.monotonic())

    def reset(self, key: str | None = None) -> None:
        """Clear one key (after a successful login), or everything (in tests)."""
        with self._lock:
            if key is None:
                self._failures.clear()
            else:
                self._failures.pop(key, None)
