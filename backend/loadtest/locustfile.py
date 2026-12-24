"""Pruebas de carga de osint-intel con Locust (PW-T03).

Escenarios de LECTURA contra la API. Excluidos a proposito:
- POST /raw-items/ingest-stream y /raw-items/ingest-real: publican en Kafka o disparan
  scraping de fuentes externas. Cargarlos no mide la API, mide las fuentes y el broker.
- GET /dashboard/resumen: consulta fuentes OSINT externas (bomberos, etc.) en cada peticion.

Uso (desde backend/, con el stack de desarrollo levantado):
  locust -f loadtest/locustfile.py --host http://127.0.0.1:8001 --headless \
         --users 50 --spawn-rate 10 --run-time 2m --csv loadtest/resultados/50u

Credenciales: LOCUST_USER y LOCUST_PASSWORD en el entorno. No se guardan en el repositorio.
Se hace un solo login por ejecucion (el limite de login es 5/min por IP).
"""

import os
import threading

from locust import HttpUser, between, task

_token: str | None = None
_token_lock = threading.Lock()


def _get_token(client) -> str:
    global _token
    with _token_lock:
        if _token is None:
            user = os.environ.get("LOCUST_USER")
            password = os.environ.get("LOCUST_PASSWORD")
            if not user or not password:
                raise RuntimeError("Define LOCUST_USER y LOCUST_PASSWORD en el entorno")
            resp = client.post(
                "/auth/login",
                json={"username": user, "password": password},
                name="/auth/login",
            )
            if resp.status_code != 200:
                raise RuntimeError(f"Login de prueba fallido: HTTP {resp.status_code}")
            _token = resp.json()["access_token"]
    return _token


class LectorOsint(HttpUser):
    """Analista que consulta la API: eventos, su propio perfil y un endpoint sin autenticacion."""

    wait_time = between(1, 3)

    def on_start(self):
        self.client.headers["Authorization"] = f"Bearer {_get_token(self.client)}"

    @task(3)
    def eventos(self):
        self.client.get("/events", name="/events")

    @task(2)
    def perfil(self):
        self.client.get("/auth/me", name="/auth/me")

    @task(1)
    def salud(self):
        self.client.get("/health/live", name="/health/live")
