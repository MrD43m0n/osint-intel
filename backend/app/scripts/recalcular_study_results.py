"""Recalcula los resultados de todos los ejercicios con sesiones cerradas.

Úsalo una vez tras desplegar la etapa de resultados, para sesiones cerradas antes de ese cambio.
Uso (desde backend/):
    python -m app.scripts.recalcular_study_results
"""
import sys

from app.core.database import SessionLocal
from app.services.study_results import recalcular_todo


def main() -> int:
    db = SessionLocal()
    try:
        n = recalcular_todo(db)
    finally:
        db.close()
    print(f"Recalculados {n} ejercicios y fases.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
