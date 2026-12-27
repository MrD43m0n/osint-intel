"""Borra los datos DEMO del estudio. Sin --confirmar solo muestra cuántos registros borraría.

Uso (desde backend/):
    python -m app.scripts.purge_study_demo              # simulación
    python -m app.scripts.purge_study_demo --confirmar  # borra de verdad
"""
import argparse
import sys

from app.core.database import SessionLocal
from app.services.study_demo import purgar_demo


def main() -> int:
    parser = argparse.ArgumentParser(description="Purga los datos DEMO del estudio")
    parser.add_argument("--confirmar", action="store_true", help="borra de verdad (sin esto, solo simula)")
    args = parser.parse_args()
    db = SessionLocal()
    try:
        r = purgar_demo(db, confirmar=args.confirmar)
    finally:
        db.close()
    accion = "Borrado" if args.confirmar else "Se borraría"
    print(f"{accion}: {r['sesiones']} sesiones demo, {r['participantes']} participantes demo, "
          f"{r['resultados']} resultados marcados DEMO.")
    if not args.confirmar:
        print("Simulación: para borrar, ejecuta el comando con --confirmar.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
