"""In-process request metrics for the Grid07 API (standard library only)."""

from __future__ import annotations

import math
import threading
import time
from collections import deque

WINDOW_SIZE = 1_000  # latency samples kept per endpoint


def percentile(samples: list[float], pct: float) -> float:
    """Nearest-rank percentile; returns 0.0 for an empty list."""
    if not samples:
        return 0.0
    ordered = sorted(samples)
    rank = max(1, math.ceil(pct / 100 * len(ordered)))
    return ordered[rank - 1]


class MetricsRecorder:
    """Thread-safe counters and rolling latency windows per endpoint."""

    def __init__(self, window_size: int = WINDOW_SIZE) -> None:
        self._lock = threading.Lock()
        self._window_size = window_size
        self._started = time.time()
        self._endpoints: dict[str, dict] = {}

    def record(self, endpoint: str, status: int, latency_ms: float) -> None:
        with self._lock:
            stats = self._endpoints.setdefault(
                endpoint,
                {"count": 0, "errors": 0, "latencies": deque(maxlen=self._window_size)},
            )
            stats["count"] += 1
            if status >= 400:
                stats["errors"] += 1
            stats["latencies"].append(latency_ms)

    def snapshot(self) -> dict:
        with self._lock:
            endpoints = {}
            total_requests = 0
            total_errors = 0
            for name, stats in sorted(self._endpoints.items()):
                samples = list(stats["latencies"])
                total_requests += stats["count"]
                total_errors += stats["errors"]
                endpoints[name] = {
                    "requests": stats["count"],
                    "errors": stats["errors"],
                    "p50_ms": round(percentile(samples, 50), 2),
                    "p95_ms": round(percentile(samples, 95), 2),
                    "max_ms": round(max(samples), 2) if samples else 0.0,
                }
            return {
                "uptime_s": round(time.time() - self._started, 1),
                "total_requests": total_requests,
                "total_errors": total_errors,
                "window_size": self._window_size,
                "endpoints": endpoints,
            }

    def reset(self) -> None:
        with self._lock:
            self._endpoints.clear()
            self._started = time.time()
