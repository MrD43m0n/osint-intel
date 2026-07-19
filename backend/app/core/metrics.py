import threading
from collections import defaultdict
from app.utils.time_utils import utcnow


class MetricsCollector:
    def __init__(self):
        self._lock = threading.Lock()
        self._request_count = defaultdict(int)
        self._request_errors = defaultdict(int)
        self._request_latency = defaultdict(list)
        self._pipeline_items = defaultdict(int)
        self._pipeline_errors = defaultdict(int)
        self._start_time = utcnow()

    def record_request(self, method: str, path: str, status_code: int, duration_ms: float):
        with self._lock:
            key = f"{method} {path}"
            self._request_count[key] += 1
            if status_code >= 400:
                self._request_errors[key] += 1
            self._request_latency[key].append(duration_ms)
            if len(self._request_latency[key]) > 1000:
                self._request_latency[key] = self._request_latency[key][-500:]

    def record_pipeline(self, stage: str, success: bool = True):
        with self._lock:
            if success:
                self._pipeline_items[stage] += 1
            else:
                self._pipeline_errors[stage] += 1

    def get_stats(self) -> dict:
        with self._lock:
            requests = {}
            for key in self._request_count:
                latencies = self._request_latency.get(key, [])
                avg_ms = sum(latencies) / len(latencies) if latencies else 0
                p95_ms = sorted(latencies)[int(len(latencies) * 0.95)] if latencies else 0
                requests[key] = {
                    "count": self._request_count[key],
                    "errors": self._request_errors[key],
                    "avg_latency_ms": round(avg_ms, 1),
                    "p95_latency_ms": round(p95_ms, 1),
                }

            pipeline = {}
            for stage in self._pipeline_items:
                pipeline[stage] = {
                    "processed": self._pipeline_items[stage],
                    "errors": self._pipeline_errors.get(stage, 0),
                }

            return {
                "uptime_since": self._start_time.isoformat() if self._start_time else None,
                "requests": requests,
                "pipeline": pipeline,
            }

    def reset(self):
        with self._lock:
            self._request_count.clear()
            self._request_errors.clear()
            self._request_latency.clear()
            self._pipeline_items.clear()
            self._pipeline_errors.clear()
            self._start_time = utcnow()


metrics = MetricsCollector()
