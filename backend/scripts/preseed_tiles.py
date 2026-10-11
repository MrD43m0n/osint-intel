"""
Precarga el cache de tiles de Lima para que el mapa abra rapido la primera vez.

Los tiles se descargan de Esri (~350 ms cada uno) y quedan en disco; despues el
proxy los sirve en ~3 ms. Es reanudable: si el proceso se corta, solo descarga
lo que falta.

Uso:
    ./venv/bin/python -m scripts.preseed_tiles                # Lima z10-z16
    ./venv/bin/python -m scripts.preseed_tiles --max-zoom 17  # mas detalle
    ./venv/bin/python -m scripts.preseed_tiles --styles streets,satellite

Nota: solo se precarga Lima. El resto del Peru (p.ej. sismos) se sigue
sirviendo bajo demanda y tambien queda cacheado en cuanto se mira.
"""

import argparse
import math
import sys
import time
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from queue import Empty, Queue

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.routes.tiles import CACHE_DIR, HEADERS, STYLES, TTL_SECONDS  # noqa: E402

# Lima metropolita: desde Punta Hermosa al sur hasta Los Olivos/Chorrillos al
# oeste, incluyendo Callao, Miraflores, San Isidro, Surco y VES.
PRESETS = {
    "lima": dict(lat0=-12.25, lon0=-77.30, lat1=-11.93, lon1=-76.88),
    "peru": dict(lat0=-18.35, lon0=-81.35, lat1=-0.05, lon1=-68.65),
}


def parse_bounds(spec):
    if spec in PRESETS:
        return PRESETS[spec]
    parts = spec.split(",")
    if len(parts) != 4:
        raise SystemExit(f"bounds invalido: {spec}")
    lat0, lon0, lat1, lon1 = (float(v) for v in parts)
    return dict(lat0=lat0, lon0=lon0, lat1=lat1, lon1=lon1)


def tiles_for_zoom(bounds, z):
    n = 2**z

    def tx(lon):
        return int((lon + 180) / 360 * n)

    def ty(lat):
        return int((1 - math.asinh(math.tan(math.radians(lat)) / math.pi)) / 2 * n)

    x0, x1 = sorted([tx(bounds["lon0"]), tx(bounds["lon1"])])
    y0, y1 = sorted([ty(bounds["lat0"]), ty(bounds["lat1"])])
    return [(z, x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)]


def is_cached(style, z, x, y):
    p = CACHE_DIR / style / str(z) / str(x) / f"{y}.png"
    if not p.exists():
        return False
    return (time.time() - p.stat().st_mtime) < TTL_SECONDS


def fetch_one(client, style, z, x, y):
    base = STYLES[style][0]
    try:
        r = client.get(f"{base}/{z}/{y}/{x}")
        if r.status_code != 200 or not r.content or len(r.content) > 4 * 1024 * 1024:
            return False
    except httpx.HTTPError:
        return False
    p = CACHE_DIR / style / str(z) / str(x) / f"{y}.png"
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".png.part")
    tmp.write_bytes(r.content)
    tmp.replace(p)
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--min-zoom", type=int, default=10)
    ap.add_argument("--max-zoom", type=int, default=16)
    ap.add_argument("--styles", default="streets",
                    help="separados por coma: streets,satellite,topo,dark")
    ap.add_argument("--workers", type=int, default=10,
                    help="10 conexiones: suficiente y no satura al proveedor")
    ap.add_argument("--bounds", default="lima",
                    help="lima | peru | 'lat0,lon0,lat1,lon1'")
    args = ap.parse_args()

    bounds = parse_bounds(args.bounds)
    styles = [s.strip() for s in args.styles.split(",") if s.strip()]
    for s in styles:
        if s not in STYLES:
            raise SystemExit(f"estilo desconocido: {s}")

    targets = []
    for style in styles:
        for z in range(args.min_zoom, args.max_zoom + 1):
            style_max = STYLES[style][1]
            if z > style_max:
                continue
            for tile in tiles_for_zoom(bounds, z):
                targets.append((style, *tile))

    pending = [t for t in targets if not is_cached(*t)]
    print(f"estilos      : {', '.join(styles)}")
    print(f"region       : {args.bounds}  {bounds}")
    print(f"zoom         : {args.min_zoom}-{args.max_zoom}")
    print(f"tiles total  : {len(targets)}")
    print(f"ya en cache  : {len(targets) - len(pending)}")
    print(f"por descargar: {len(pending)}")
    if not pending:
        print("nada que hacer")
        return

    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()
    state = {"done": 0, "failed": 0}
    guard = threading.Lock()

    def worker(queue):
        with httpx.Client(headers=HEADERS, timeout=25.0, follow_redirects=True) as client:
            while True:
                try:
                    style, z, x, y = queue.get_nowait()
                except Empty:
                    return
                ok = fetch_one(client, style, z, x, y)
                with guard:
                    state["done" if ok else "failed"] += 1

    q = Queue()
    for t in pending:
        q.put(t)

    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        futures = [ex.submit(worker, q) for _ in range(args.workers)]
        while any(not f.done() for f in futures):
            time.sleep(5)
            el = time.perf_counter() - t0
            done, failed = state["done"], state["failed"]
            rate = done / el if el else 0
            eta = (len(pending) - done - failed) / rate if rate else 0
            pct = done / len(pending) * 100
            print(
                f"  {done}/{len(pending)} ({pct:.1f}%)  fallidos={failed}  "
                f"{rate:.1f} tiles/s  ETA {eta/60:.1f} min",
                flush=True,
            )

    done, failed = state["done"], state["failed"]
    print(f"listo: {done} descargados, {failed} fallidos en {(time.perf_counter()-t0)/60:.1f} min")


if __name__ == "__main__":
    main()
