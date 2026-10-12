"""Prueba E2E del pipeline Kafka de inteligencia (Fase 2 de reparación).

Publica UN mensaje sintético en ``raw-items`` y verifica que atraviesa
``nlp-results`` -> ``event-results`` -> ``risk-results``/``alerts``:
se debe crear un Event y una Alert asociada al mensaje.

No borra ni modifica datos existentes: sólo agrega filas identificables por
el marcador ``[PRUEBA-SACCOE]`` (título) y la fuente ``prueba_saccoe``.

Uso (con Kafka, Redis y la BD levantados):

    cd backend && ./venv/bin/python scripts/e2e_pipeline_test.py

Devuelve código 0 si crea Event + Alert, 1 si falla o expira.
"""
from __future__ import annotations

import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.database import SessionLocal  # noqa: E402
from app.core.kafka_producer import produce  # noqa: E402
from app.models.event import Event  # noqa: E402
from app.models.alert import Alert  # noqa: E402
from app.services.streaming.pipeline import start_pipeline  # noqa: E402

MARKER = "[PRUEBA-SACCOE]"
SOURCE = "prueba_saccoe"


def main() -> int:
    print("== E2E pipeline [PRUEBA-SACCOE] ==")
    start_pipeline()
    print("consumidores iniciados, esperando suscripción...")
    time.sleep(10)

    payload = {
        "id": f"e2e-{int(time.time())}",
        "title": f"{MARKER} Prueba de pipeline E2E",
        "content": (
            f"{MARKER} Evento sintético de verificación del pipeline. "
            "Sismo de magnitud 4.2 percibido en Lima. Prueba controlada."
        ),
        "source": SOURCE,
        "url": None,
        "pipeline_trace_id": f"e2e-{int(time.time())}",
    }

    if not produce("raw_items", payload):
        print("ERROR: no se pudo publicar en raw-items (Kafka no disponible)")
        return 1
    print("mensaje publicado en raw-items; esperando propagación...")

    db = SessionLocal()
    try:
        deadline = time.time() + 60
        event = None
        while time.time() < deadline:
            event = (
                db.query(Event)
                .filter(Event.title.like(f"%{MARKER}%"))
                .order_by(Event.id.desc())
                .first()
            )
            if event is not None:
                break
            db.expire_all()
            time.sleep(2)

        if event is None:
            print("FALLO: no se creó el Event a partir del mensaje sintético")
            return 1
        print(f"OK Event id={event.id} title={event.title!r} "
              f"risk={event.risk_score} level={event.risk_level}")

        alert = (
            db.query(Alert)
            .filter(Alert.event_id == event.id)
            .order_by(Alert.id.desc())
            .first()
        )
        if alert is None:
            print("FALLO: el Event se creó pero no se generó Alert")
            return 1
        print(f"OK Alert id={alert.id} severity={alert.severity} "
              f"score={alert.risk_score}")
        print("== E2E OK: pipeline completo (raw-items->alerts) ==")
        return 0
    finally:
        db.close()


if __name__ == "__main__":
    code = main()
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(code)
