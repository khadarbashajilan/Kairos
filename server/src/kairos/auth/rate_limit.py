"""Fixed-window attempt limits held in this process's memory.

Suits a single API process: counts reset on restart and are not shared between instances.
"""

from datetime import timedelta
from threading import Lock
from time import monotonic


# (scope, subject) -> (when its window ends, attempts in that window)
_counters: dict[tuple[str, str], tuple[float, int]] = {}
# Synchronous routes run in parallel threads.
_lock = Lock()
_next_cleanup = 0.0


def allow_attempt(scope: str, subject: str, *, limit: int, window: timedelta) -> bool:
    """Count an attempt by this subject and return False once it exceeds the limit."""
    global _next_cleanup
    with _lock:
        now = monotonic()
        # Forget finished windows once a minute, so memory does not grow without end.
        if now >= _next_cleanup:
            for key in [key for key, (ends_at, _) in _counters.items() if ends_at <= now]:
                del _counters[key]
            _next_cleanup = now + 60
        ends_at, attempts = _counters.get((scope, subject), (0.0, 0))
        if ends_at <= now:
            ends_at, attempts = now + window.total_seconds(), 0
        _counters[(scope, subject)] = (ends_at, attempts + 1)
    return attempts < limit


def reset() -> None:
    """Forget all attempts."""
    with _lock:
        _counters.clear()
