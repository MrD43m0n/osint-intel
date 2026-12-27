"""Carga el catálogo de ejercicios del estudio desde app/data/study_exercises/E*.json.

Idempotente: volver a ejecutarlo sin cambios no modifica nada. Una plantilla congelada no se toca.
Uso (desde backend/, con la base migrada con `alembic upgrade head`):
    python -m app.scripts.load_study_exercises
Devuelve código 1 si algún archivo tiene errores; los demás igual se cargan.
"""
import sys

from app.core.database import SessionLocal
from app.services.study_catalog import CATALOG_DIR, load_directory


def main() -> int:
    db = SessionLocal()
    try:
        report = load_directory(db, CATALOG_DIR)
    finally:
        db.close()
    for line in report.lines:
        print(line)
    for error in report.errors:
        print(f"ERROR {error}", file=sys.stderr)
    return 1 if report.errors else 0


if __name__ == "__main__":
    sys.exit(main())
