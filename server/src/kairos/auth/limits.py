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
        self.requests_per_minute = requests_per_minute
        self.windows: OrderedDict[str, RequestWindow] = OrderedDict()
        self.capacity = CapacityLimiter(concurrency)

    @contextmanager
    def reserve(self, client: str) -> Iterator[None]:
        try:
            self.capacity.acquire_nowait()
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
            self.capacity.release()

    def _count_request(self, client: str) -> None:
        now = monotonic()
        while self.windows:
            oldest = next(iter(self.windows.values()))
            if oldest.expires_at > now:
                break
            self.windows.popitem(last=False)

        window = self.windows.get(client)
        if window is None:
            if len(self.windows) >= MAX_CLIENTS:
                self._rate_limited(next(iter(self.windows.values())).expires_at - now)
            window = self.windows[client] = RequestWindow(now + WINDOW_SECONDS)

        if window.count >= self.requests_per_minute:
            self._rate_limited(window.expires_at - now)
        window.count += 1

    @staticmethod
    def _rate_limited(retry_after: float) -> NoReturn:
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            "Too many registration requests. Try again later.",
            headers={"Retry-After": str(ceil(retry_after))},
        )
