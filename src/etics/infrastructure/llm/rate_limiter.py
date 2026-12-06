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
        min_interval: float = 0.0,
        sleep: Callable[[float], None] = time.sleep,
        now: Callable[[], float] = time.monotonic,
    ) -> None:
        self._limit = tokens_per_minute
        self._min_interval = min_interval
        self._sleep = sleep
        self._now = now
        self._window: deque[tuple[float, int]] = deque()
        self._last_call: float | None = None

    def acquire(self, tokens: int) -> None:
        """Bloque jusqu'à ce que `tokens` tiennent dans la fenêtre, puis les réserve.

        Un écart minimal (`min_interval`) entre deux appels évite, même sous le plafond de
        jetons, de dépasser une limite serveur en nombre de requêtes par minute.
        """
        budget = min(tokens, self._limit)  # une requête plus grosse que la limite ne bloque pas
        while self._used() + budget > self._limit:
            oldest_time, _ = self._window[0]
            self._sleep(max(oldest_time + WINDOW_SECONDS - self._now(), 0.0) + 0.01)
        if self._last_call is not None:
            remaining = self._min_interval - (self._now() - self._last_call)
            if remaining > 0:
                self._sleep(remaining)
        self._window.append((self._now(), budget))
        self._last_call = self._now()

    def _used(self) -> int:
        horizon = self._now() - WINDOW_SECONDS
        while self._window and self._window[0][0] <= horizon:
            self._window.popleft()
        return sum(tokens for _, tokens in self._window)
