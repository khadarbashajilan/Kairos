from collections import OrderedDict
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from math import ceil
from time import monotonic
from typing import NoReturn

from anyio import CapacityLimiter, WouldBlock
from fastapi import HTTPException, status


WINDOW_SECONDS = 60
MAX_CLIENTS = 4096


@dataclass
class RequestWindow:
    expires_at: float
    count: int = 0


class RegistrationLimits:
    def __init__(self, requests_per_minute: int, concurrency: int) -> None:
        self._requests_per_minute = requests_per_minute
        self._windows: OrderedDict[str, RequestWindow] = OrderedDict()
        self._capacity = CapacityLimiter(concurrency)

    @contextmanager
    def reserve(self, client: str) -> Iterator[None]:
        """Hold a worker slot while a registration is in progress."""
        try:
            self._capacity.acquire_nowait()
        except WouldBlock:
            raise HTTPException(
                status.HTTP_503_SERVICE_UNAVAILABLE,
                "Registration is busy. Try again shortly.",
                headers={"Retry-After": "1"},
            ) from None

        try:
            self._count_request(client)
            yield
        finally:
            self._capacity.release()

    def _count_request(self, client: str) -> None:
        now = monotonic()
        # Windows expire in insertion order because all have the same lifetime.
        while self._windows:
            oldest = next(iter(self._windows.values()))
            if oldest.expires_at > now:
                break
            self._windows.popitem(last=False)

        window = self._windows.get(client)
        if window is None:
            if len(self._windows) >= MAX_CLIENTS:
                oldest = next(iter(self._windows.values()))
                self._rate_limited(oldest.expires_at - now)
            window = RequestWindow(now + WINDOW_SECONDS)
            self._windows[client] = window

        if window.count >= self._requests_per_minute:
            self._rate_limited(window.expires_at - now)
        window.count += 1

    @staticmethod
    def _rate_limited(retry_after: float) -> NoReturn:
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            "Too many registration requests. Try again later.",
            headers={"Retry-After": str(ceil(retry_after))},
        )
