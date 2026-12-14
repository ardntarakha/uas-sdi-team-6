"""Small in-process request metrics for the demo dashboard."""

from collections import deque
from threading import Lock
import time


class Metrics:
    def __init__(self, max_samples=1000):
        self._lock = Lock()
        self._samples = deque(maxlen=max_samples)

    def record(self, status, duration_ms):
        with self._lock:
            self._samples.append({"status": status, "duration_ms": duration_ms, "recorded_at": time.monotonic()})

    def snapshot(self):
        with self._lock:
            samples = list(self._samples)
        total = len(samples)
        errors = sum(1 for s in samples if s["status"] >= 500)
        valid = sum(1 for s in samples if s["status"] < 400)
        alert_samples = samples[-100:]
        alert_errors = sum(1 for s in alert_samples if s["status"] >= 500)
        latencies = sorted(s["duration_ms"] for s in samples)
        p95 = latencies[max(0, int(0.95 * len(latencies) + 0.999999) - 1)] if latencies else 0
        age = time.monotonic() - samples[-1]["recorded_at"] if samples else None
        return {
            "window": f"last {total} requests (max 1000), since process start",
            "denominator": total,
            "valid_requests": valid,
            "error_requests": errors,
            "success_rate_percent": round(valid / total * 100, 2) if total else None,
            "p95_ms": round(p95, 2),
            "alert_window": f"last {len(alert_samples)} requests (max 100)",
            "alert": "error rate above 5%" if len(alert_samples) >= 10 and alert_errors / len(alert_samples) > 0.05 else None,
            "data_age_seconds": round(age, 1) if age is not None else None,
            "stale": age is None or age > 60,
        }
