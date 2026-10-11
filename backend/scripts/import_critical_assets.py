"""Importa activos criticos desde un TSV a cop_critical_assets.

Uso:
    PYTHONPATH=. ./venv/bin/python -m scripts.import_critical_assets data/activos_criticos_lima.tsv

Mapeo de columnas (el TSV trae una columna de mas que el encabezado original):
    tipo            -> asset_type
    estado          -> status
    nombre          -> name
    categoria_Grado -> capacity   (MAY/CAP/TEN/ALF, el grado del responsable)
    contacto        -> contact
    latitud/longitud-> lat/lng
    region          -> region
    telefono        -> description ("Telefono: ...")

Idempotente: si ya existe un activo con el mismo nombre y las mismas
coordenadas no lo duplica, lo actualiza.
"""
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.database import SessionLocal
from app.models.cop import CriticalAsset

REQUIRED = ("nombre", "latitud", "longitud")


def load(path: Path) -> list:
    rows = []
    with path.open(encoding="utf-8") as fh:
        for lineno, row in enumerate(csv.DictReader(fh, delimiter="\t"), start=2):
            faltan = [c for c in REQUIRED if not (row.get(c) or "").strip()]
            if faltan:
                print(f"  linea {lineno}: SKIP, faltan {faltan}")
                continue
            try:
                lat = float(row["latitud"])
                lng = float(row["longitud"])
            except ValueError:
                print(f"  linea {lineno}: SKIP, coordenadas no numericas")
                continue
            if not (-90 <= lat <= 90 and -180 <= lng <= 180):
                print(f"  linea {lineno}: SKIP, fuera de rango")
                continue
            rows.append(row)
    return rows


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 1

    path = Path(sys.argv[1])
    rows = load(path)
    print(f"filas validas: {len(rows)}")

    db = SessionLocal()
    creados = actualizados = 0
    try:
        for row in rows:
            nombre = row["nombre"].strip()
            lat = float(row["latitud"])
            lng = float(row["longitud"])
            grado = (row.get("categoria_Grado") or "").strip()
            contacto = (row.get("contacto") or "").strip()
            telefono = (row.get("telefono") or "").strip()
            capacidad = (row.get("capacidad") or "").strip()
            estado = (row.get("estado") or "").strip()

            desc = " / ".join(p for p in (
                f"Grado: {grado}" if grado and grado != "-" else "",
                f"Telefono: {telefono}" if telefono and telefono != "-" else "",
                f"Capacidad: {capacidad}" if capacidad and capacidad != "-" else "",
            ) if p)

            asset = (
                db.query(CriticalAsset)
                .filter(CriticalAsset.name == nombre)
                .filter(CriticalAsset.lat == lat)
                .filter(CriticalAsset.lng == lng)
                .first()
            )
            if asset:
                asset.asset_type = (row.get("tipo") or "").strip()
                asset.status = estado or asset.status
                asset.contact = contacto or None
                asset.capacity = grado or None
                asset.description = desc or None
                asset.region = (row.get("region") or "").strip() or None
                actualizados += 1
            else:
                db.add(CriticalAsset(
                    name=nombre,
                    asset_type=(row.get("tipo") or "").strip(),
                    status=estado or "operativo",
                    contact=contacto or None,
                    capacity=grado or None,
                    description=desc or None,
                    lat=lat,
                    lng=lng,
                    region=(row.get("region") or "").strip() or None,
                ))
                creados += 1

        db.commit()
        print(f"creados: {creados} | actualizados: {actualizados}")
        print(f"total en cop_critical_assets: {db.query(CriticalAsset).filter(CriticalAsset.deleted_at.is_(None)).count()}")
        return 0
    except Exception as exc:
        db.rollback()
        print(f"ERROR: {type(exc).__name__}: {exc}")
        return 1
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())
