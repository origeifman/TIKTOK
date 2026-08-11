"""A frames-per-second counter.

Naive version: measure how long one frame took, FPS = 1 / that. The problem is
it jumps around wildly and is unreadable on screen.

This version remembers the timestamps of the last N frames and measures across
the whole window, which gives a number that is stable enough to read while
still reacting within about a second when things slow down.
"""

from __future__ import annotations

import time
from collections import deque


class FpsCounter:
    def __init__(self, window: int = 30) -> None:
        # A deque with maxlen automatically drops the oldest item when full,
        # so this stays exactly `window` timestamps long forever.
        self._timestamps: deque[float] = deque(maxlen=window)

    def tick(self) -> None:
        """Call once per frame, right after the frame is processed."""
        # perf_counter is a high-resolution clock meant for measuring durations.
        # (time.time() can jump if the system clock is adjusted.)
        self._timestamps.append(time.perf_counter())

    @property
    def fps(self) -> float:
        """Average frames per second over the recent window. 0.0 while warming up."""
        if len(self._timestamps) < 2:
            return 0.0
        elapsed = self._timestamps[-1] - self._timestamps[0]
        if elapsed <= 0:
            return 0.0
        # N timestamps have N-1 gaps between them.
        return (len(self._timestamps) - 1) / elapsed
