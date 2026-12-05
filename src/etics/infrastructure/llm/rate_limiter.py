"""Limiteur de débit côté client, en jetons par minute (fenêtre glissante)."""

import time
from collections import deque
from collections.abc import Callable

WINDOW_SECONDS = 60.0


class TokenRateLimiter:
    """Attend, si nécessaire, avant un appel pour ne pas dépasser `tokens_per_minute`."""

    def __init__(
        self,
        tokens_per_minute: int,
        *,
        sleep: Callable[[float], None] = time.sleep,
        now: Callable[[], float] = time.monotonic,
    ) -> None:
        self._limit = tokens_per_minute
        self._sleep = sleep
        self._now = now
        self._window: deque[tuple[float, int]] = deque()

    def acquire(self, tokens: int) -> None:
        """Bloque jusqu'à ce que `tokens` tiennent dans la fenêtre, puis les réserve."""
        budget = min(tokens, self._limit)  # une requête plus grosse que la limite ne bloque pas
        while self._used() + budget > self._limit:
            oldest_time, _ = self._window[0]
            self._sleep(max(oldest_time + WINDOW_SECONDS - self._now(), 0.0) + 0.01)
        self._window.append((self._now(), budget))

    def _used(self) -> int:
        horizon = self._now() - WINDOW_SECONDS
        while self._window and self._window[0][0] <= horizon:
            self._window.popleft()
        return sum(tokens for _, tokens in self._window)
