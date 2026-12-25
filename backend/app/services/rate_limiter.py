
import math
import time

from collections import deque
from threading import Lock


class SlidingWindowRateLimiter:

    def __init__(
        self,
        max_requests: int = 5,
        window_seconds: float = 10.0,
    ):
        self.max_requests = max_requests
        self.window_seconds = window_seconds

        self._requests: dict[int, deque[float]] = {}
        self._lock = Lock()

    def allow(self, user_id: int) -> tuple[bool, int]:

        with self._lock:
            now = time.monotonic()

            expired_users = [
                uid
                for uid, timestamps in self._requests.items()
                if not timestamps
                or now - timestamps[-1] >= self.window_seconds
            ]

            for uid in expired_users:
                del self._requests[uid]

            timestamps = self._requests.setdefault(
                user_id,
                deque(),
            )

            while (
                timestamps
                and now - timestamps[0] >= self.window_seconds
            ):
                timestamps.popleft()

            if len(timestamps) >= self.max_requests:

                retry_after = math.ceil(
                    self.window_seconds
                    - (now - timestamps[0])
                )

                return False, max(1, retry_after)

            timestamps.append(now)

            return True, 0

    def reset(self) -> None:

        with self._lock:
            self._requests.clear()


chat_rate_limiter = SlidingWindowRateLimiter(
    max_requests=5,
    window_seconds=10.0,
)
