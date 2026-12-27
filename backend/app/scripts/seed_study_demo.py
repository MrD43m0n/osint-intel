"""Crea una sesión DEMO de E01 (postest) con datos ficticios. Purgable con purge_study_demo.

Uso (desde backend/, con la plantilla E01 congelada):
    python -m app.scripts.seed_study_demo
"""
import sys

from app.core.database import SessionLocal
from app.services.study_demo import DemoError, sembrar_demo


def main() -> int:
    db = SessionLocal()
    try:
        print(sembrar_demo(db))
        return 0
    except DemoError as exc:
        print(f"ERROR {exc}", file=sys.stderr)
        return 1
    finally:
        db.close()


if __name__ == "__main__":
    sys.exit(main())
