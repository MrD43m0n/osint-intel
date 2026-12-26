import logging
import os
import threading
from collections import defaultdict
from typing import Any, Mapping

from prometheus_client import (
    CollectorRegistry,
    Counter,
    Gauge,
    Histogram,
    generate_latest,
)

from app.utils.time_utils import utcnow

logger = logging.getLogger(__name__)

# Registro dedicado (en vez del REGISTRY global de prometheus_client) para no
# chocar con otras instancias si el módulo se recarga (p.ej. en tests).
registry = CollectorRegistry()

HTTP_REQUESTS_TOTAL = Counter(
    "http_requests_total",
    "Total de requests HTTP procesadas",
    ["method", "path", "status_code"],
    registry=registry,
)

HTTP_REQUEST_DURATION_SECONDS = Histogram(
    "http_request_duration_seconds",
    "Latencia de requests HTTP, en segundos",
    ["method", "path"],
    registry=registry,
)

PIPELINE_ITEMS_TOTAL = Counter(
    "pipeline_items_total",
    "Items procesados por el pipeline de streaming (ingesta/nlp/eventos/riesgo/alertas)",
    ["stage", "result"],
    registry=registry,
)

DB_POOL_SIZE = Gauge(
    "db_pool_size", "Tamaño configurado del pool de conexiones a la base de datos", registry=registry, multiprocess_mode="max"
)
DB_POOL_CHECKED_IN = Gauge(
    "db_pool_checked_in", "Conexiones del pool actualmente disponibles (no en uso)", registry=registry, multiprocess_mode="livesum"
)
DB_POOL_CHECKED_OUT = Gauge(
    "db_pool_checked_out", "Conexiones del pool actualmente en uso", registry=registry, multiprocess_mode="livesum"
)
DB_POOL_OVERFLOW = Gauge(
    "db_pool_overflow", "Conexiones por encima de pool_size actualmente abiertas", registry=registry, multiprocess_mode="livesum"
)

# ── RSK-007: señales base de calidad NLP (mitigación parcial) ──────────────
# No implementan drift detection estadístico; son la instrumentación mínima
# para que un dashboard/alerta futuro (PW-O02) pueda detectar degradación
# silenciosa del pipeline NLP (embeddings degenerados, clasificador poco
# seguro de sus propias predicciones).
NLP_EMBEDDING_NORM = Histogram(
    "nlp_embedding_norm",
    "Norma L2 de los embeddings generados por sentence-transformers "
    "(proxy barato: una caída/salto sostenido sugiere embeddings degenerados "
    "o desalineados, p.ej. tras un cambio de modelo o input anómalo)",
    buckets=(0.1, 0.5, 1.0, 2.0, 4.0, 6.0, 8.0, 10.0, 15.0, 20.0, float("inf")),
    registry=registry,
)

NLP_CLASSIFIER_CONFIDENCE = Histogram(
    "nlp_classifier_confidence",
    "Score de confianza de la clasificación de evento: max(predict_proba) "
    "del clasificador entrenado (LogisticRegression) o similitud coseno del "
    "fallback zero-shot contra los prototipos de categoría",
    ["method"],
    buckets=(0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0),
    registry=registry,
)


def route_label(scope: Mapping[str, Any]) -> str:
    """Etiqueta de una petición: la plantilla de la ruta (`/events/{event_id}`), no la URL.

    Con la URL literal cada id creaba series nuevas, sin límite, también con 404 y 429 (PR-82).
    Las peticiones sin ruta coincidente van a "unmatched".
    """
    route = scope.get("route")
    return getattr(route, "path", None) or "unmatched"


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

        HTTP_REQUESTS_TOTAL.labels(method=method, path=path, status_code=str(status_code)).inc()
        HTTP_REQUEST_DURATION_SECONDS.labels(method=method, path=path).observe(duration_ms / 1000.0)

    def record_pipeline(self, stage: str, success: bool = True):
        with self._lock:
            if success:
                self._pipeline_items[stage] += 1
            else:
                self._pipeline_errors[stage] += 1

        PIPELINE_ITEMS_TOTAL.labels(stage=stage, result="success" if success else "error").inc()

    def record_embedding_norm(self, norm: float) -> None:
        """Registra la norma L2 de un embedding recién generado (RSK-007).

        Proxy barato de calidad: no detecta drift semántico fino, pero una
        norma en 0 o una distribución que se desplaza/ensancha de forma
        sostenida en el tiempo es indicio de embeddings degenerados
        (texto vacío/basura, fallo silencioso del modelo, cambio de modelo).
        """
        NLP_EMBEDDING_NORM.observe(float(norm))

    def record_classifier_confidence(self, confidence: float, method: str) -> None:
        """Registra la confianza de una clasificación de evento (RSK-007).

        `method` distingue el modelo entrenado ("trained", predict_proba de
        LogisticRegression) del fallback ("zero_shot", similitud coseno), ya
        que sus escalas de confianza no son directamente comparables.
        """
        NLP_CLASSIFIER_CONFIDENCE.labels(method=method).observe(float(confidence))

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
        """Reinicia los contadores en memoria usados por get_stats()/admin.

        No reinicia las series de Prometheus: un Counter de Prometheus es
        monotónico por convención (los resets se detectan vía rate()/increase()
        del lado del scraper), así que resetearlo aquí rompería ese contrato.
        """
        with self._lock:
            self._request_count.clear()
            self._request_errors.clear()
            self._request_latency.clear()
            self._pipeline_items.clear()
            self._pipeline_errors.clear()
            self._start_time = utcnow()

    def export_prometheus(self) -> bytes:
        """Genera el texto de exposición Prometheus (text exposition format).

        Antes de serializar, refresca los gauges de pool de conexiones DB
        leyendo el estado actual del engine (import diferido para evitar
        ciclos de import con app.core.database).
        """
        try:
            from app.core.database import engine

            pool = engine.pool
            DB_POOL_SIZE.set(pool.size())
            DB_POOL_CHECKED_IN.set(pool.checkedin())
            DB_POOL_CHECKED_OUT.set(pool.checkedout())
            DB_POOL_OVERFLOW.set(pool.overflow())
        except Exception as e:
            logger.debug("No se pudo leer el pool de conexiones DB para /metrics: %s", e)

        # PR-74: con PROMETHEUS_MULTIPROC_DIR cada worker escribe sus valores en ese directorio y
        # /metrics los agrega; sin la variable se sirve solo el registro del proceso (como antes).
        multiproc_dir = os.environ.get("PROMETHEUS_MULTIPROC_DIR")
        if multiproc_dir:
            from prometheus_client import CollectorRegistry as _Registry
            from prometheus_client.multiprocess import MultiProcessCollector

            merged = _Registry()
            MultiProcessCollector(merged, path=multiproc_dir)
            return generate_latest(merged)
        return generate_latest(registry)


metrics = MetricsCollector()
