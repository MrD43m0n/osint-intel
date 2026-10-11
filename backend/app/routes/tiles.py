"""
Proxy de tiles con cache en disco.

Motivo: desde esta red cada tile de Esri tarda ~350 ms (medido), lo que hace
que abrir el mapa demore varios segundos. Este endpoint sirve el tile desde
disco (~1 ms) y solo consulta a Esri la primera vez que se pide.

Nota de seguridad: este endpoint NO lleva autenticacion a proposito. Leaflet
carga los tiles con un <img src=...> plano, que no puede enviar el header
Authorization. Exponerlo es inevitable para que el cache funcione; lo que si
se restringe es el alcance: solo los estilos de la whitelist y solo z/x/y
validos, de modo que no sirva como proxy abierto.

Este proxy tampoco protege contra que se llene el disco: no hay cuota ni
evictacion LRU todavia. El cache es de solo lectura para el cliente, pero
cualquiera que conozca la URL puede pedir tiles fuera de los bounds precargados
y hacer crecer .tilecache sin limite.

Ademas esta ruta esta exenta del rate limit global (ver EXEMPT_PREFIXES en
app/core/rate_limiter.py): una vista de mapa pide 16-30 tiles y con el limite
normal de 60/min el mapa devolvia 429 a los ~60 requests y los distritos
aparecian en blanco.

LIMITE DE COBERTURA (medido, no es un bug): los estilos vectoriales de Esri
no tienen datos de calle a partir de z17 para los distritos costeros de Lima
(Miraflores, San Isidro, Barranco, Lince, Ancon, San Bartolo devuelven un tile
plano de 2421 B con un unico color). Se verifico tambien contra Esri sin
intervenir este proxy. World_Imagery si tiene cobertura completa en esas
zonas, pero su capa de rotulos tampoco trae nombres de calle ahi. Es decir: en
la costa de Lima no se puede tener calle + nombre a z17 o superior con Esri.
Los distilledtes de la sierra (Surco, Comas, Villa El Salvador, Chorrillos,
Punta Hermosa) si funcionan. Para cubrir la costa habria que contratar un
proveedor con datos de calle completos para Peru.
"""

import os
import threading
import time
from pathlib import Path
from typing import Dict, Tuple

import httpx
from fastapi import APIRouter, HTTPException, Response
from fastapi.responses import FileResponse

router = APIRouter(prefix="/tiles", tags=["Tiles"])

ESRI = "https://server.arcgisonline.com/ArcGIS/rest/services"

# Whitelist estricta: evita convertir esto en un proxy abierto a cualquier URL.
STYLES: Dict[str, Tuple[str, int]] = {
    "streets": (f"{ESRI}/World_Street_Map/MapServer/tile", 19),
    "satellite": (f"{ESRI}/World_Imagery/MapServer/tile", 19),
    "satellite-labels": (f"{ESRI}/Reference/World_Boundaries_and_Places/MapServer/tile", 19),
    "topo": (f"{ESRI}/World_Topo_Map/MapServer/tile", 19),
    "dark": (f"{ESRI}/Canvas/World_Dark_Gray_Base/MapServer/tile", 16),
    "dark-labels": (f"{ESRI}/Canvas/World_Dark_Gray_Reference/MapServer/tile", 16),
}

MAX_ZOOM = 19
# Los tiles de Esri son practicamente inmutables y su cache HTTP es de 24 h.
# En disco los guardamos mas tiempo porque no hay ancho de banda que gastar.
TTL_SECONDS = 30 * 24 * 3600
MAX_TILE_BYTES = 4 * 1024 * 1024

CACHE_DIR = Path(os.getenv("TILE_CACHE_DIR", Path(__file__).resolve().parents[2] / ".tilecache"))

_locks: Dict[str, threading.Lock] = {}
_locks_guard = threading.Lock()

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; osint-intel/1.0)",
    "Referer": "http://localhost:3000/",
}


def _lock_for(key: str) -> threading.Lock:
    with _locks_guard:
        if key not in _locks:
            _locks[key] = threading.Lock()
        return _locks[key]


def _cache_path(style: str, z: int, x: int, y: int) -> Path:
    return CACHE_DIR / style / str(z) / str(x) / f"{y}.png"


def _valid(style: str, z: int, x: int, y: int) -> Tuple[str, int]:
    if style not in STYLES:
        raise HTTPException(404, "Estilo de mapa desconocido")
    base, style_max_zoom = STYLES[style]
    if z < 0 or z > min(MAX_ZOOM, style_max_zoom):
        raise HTTPException(404, "Zoom fuera de rango para este estilo")
    limit = 2**z
    if not (0 <= x < limit) or not (0 <= y < limit):
        raise HTTPException(404, "Coordenadas de tile fuera de rango")
    return base, style_max_zoom


@router.get("/{style}/{z}/{x}/{y}.png")
def get_tile(style: str, z: int, x: int, y: int):
    base, _ = _valid(style, z, x, y)
    path = _cache_path(style, z, x, y)

    if path.exists() and (time.time() - path.stat().st_mtime) < TTL_SECONDS:
        return FileResponse(path, media_type="image/png", headers={"Cache-Control": "public, max-age=86400"})

    # Un solo fetch por tile: sin esto, N pestanas abiertas en la misma vista
    # lancen N peticiones a Esri a la vez.
    key = f"{style}/{z}/{x}/{y}"
    with _lock_for(key):
        if path.exists() and (time.time() - path.stat().st_mtime) < TTL_SECONDS:
            return FileResponse(path, media_type="image/png", headers={"Cache-Control": "public, max-age=86400"})
        try:
            resp = httpx.get(f"{base}/{z}/{y}/{x}", headers=HEADERS, timeout=20.0, follow_redirects=True)
        except httpx.HTTPError:
            raise HTTPException(502, "No se pudo obtener el tile")
        if resp.status_code != 200 or not resp.content:
            raise HTTPException(502, "El proveedor de tiles no devolvio el tile")
        if len(resp.content) > MAX_TILE_BYTES:
            raise HTTPException(502, "Respuesta de tile demasiado grande")

        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".png.part")
        tmp.write_bytes(resp.content)
        tmp.replace(path)

    return Response(
        content=path.read_bytes(),
        media_type="image/png",
        headers={"Cache-Control": "public, max-age=86400"},
    )


@router.get("/cache/stats")
def cache_stats():
    """Tamano del cache en disco y cuantos tiles hay."""
    total_bytes = 0
    total_tiles = 0
    per_style = {}
    if CACHE_DIR.exists():
        for style_dir in CACHE_DIR.iterdir():
            if not style_dir.is_dir():
                continue
            s_bytes = s_tiles = 0
            for p in style_dir.rglob("*.png"):
                try:
                    s_bytes += p.stat().st_size
                    s_tiles += 1
                except OSError:
                    continue
            per_style[style_dir.name] = {"tiles": s_tiles, "mb": round(s_bytes / 1024 / 1024, 2)}
            total_bytes += s_bytes
            total_tiles += s_tiles
    return {
        "tiles": total_tiles,
        "mb": round(total_bytes / 1024 / 1024, 2),
        "per_style": per_style,
        "dir": str(CACHE_DIR),
    }
