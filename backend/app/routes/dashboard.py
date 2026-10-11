from fastapi import APIRouter, Query
from app.core.redis_cache import cache as external_cache
from app.routes.mapa import (
    EXTERNAL_CACHE_TTL,
    fetch_bomberos_raw, fetch_cnat_raw, fetch_militares_raw,
    fetch_noticias_raw, fetch_sismos_raw, fetch_sutran_raw,
)
from concurrent.futures import ThreadPoolExecutor, as_completed

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/resumen")
def get_dashboard_resumen(
    fecha_desde: str | None = Query(None, description="YYYY-MM-DD"),
    fecha_hasta: str | None = Query(None, description="YYYY-MM-DD"),
):
    def fetch_bomberos():
        try:
            incidents = fetch_bomberos_raw()
            with_coords = [i for i in incidents if i.get("lat")]
            activos = [i for i in with_coords if i.get("estado", "").upper() not in ("ANULADO", "FINALIZADO", "CANCELADO", "CERRADO")]
            return {
                "total": len(incidents),
                "con_coordenadas": len(with_coords),
                "activos": len(activos),
                "items": with_coords[:5],
                "source": "bomberos",
                "label": "Bomberos",
                "color": "#ef4444",
            }
        except Exception:
            return {"total": 0, "source": "bomberos", "items": [], "error": True}

    def fetch_sismos():
        try:
            reportes = fetch_sismos_raw()
            fuertes = [r for r in reportes if r.get("magnitud", 0) >= 4]
            return {
                "total": len(reportes),
                "fuertes": len(fuertes),
                "items": sorted(fuertes, key=lambda x: x.get("magnitud", 0), reverse=True)[:5],
                "source": "sismos",
                "label": "Sismos",
                "color": "#f97316",
            }
        except Exception:
            return {"total": 0, "source": "sismos", "items": [], "error": True}

    def fetch_tsunamis():
        try:
            eventos = fetch_cnat_raw()
            alertas = [e for e in eventos if "ALARMA" in (e.get("evaluacion", "") or "").upper() or "ALERTA" in (e.get("evaluacion", "") or "").upper()]
            return {
                "total": len(eventos),
                "alertas": len(alertas),
                "items": alertas[:5] or sorted(eventos, key=lambda x: x.get("magnitud", 0), reverse=True)[:3],
                "source": "cnat",
                "label": "Tsunamis",
                "color": "#06b6d4",
            }
        except Exception:
            return {"total": 0, "source": "cnat", "items": [], "error": True}

    def fetch_noticias():
        try:
            all_n = fetch_noticias_raw(fecha_desde, fecha_hasta)
            high_n = [n for n in all_n if (n.get("valor", 0) or 0) >= 25]
            return {
                "total": len(all_n),
                "alto_valor": len(high_n),
                "items": high_n[:5],
                "source": "noticias",
                "label": "Noticias Perú",
                "color": "#3b82f6",
            }
        except Exception:
            return {"total": 0, "source": "noticias", "items": [], "error": True}

    def fetch_militares():
        try:
            all_m = fetch_militares_raw(fecha_desde, fecha_hasta)
            high_m = [m for m in all_m if (m.get("valor", 0) or 0) >= 25]
            return {
                "total": len(all_m),
                "alto_valor": len(high_m),
                "items": high_m[:5],
                "source": "militares",
                "label": "Noticias Militares",
                "color": "#22c55e",
            }
        except Exception:
            return {"total": 0, "source": "militares", "items": [], "error": True}

    def fetch_sutran():
        try:
            data = fetch_sutran_raw()
            interrumpido = data.get("interrumpido") or []
            restringido = data.get("restringido") or []
            normal = data.get("normal") or []
            items = interrumpido + restringido + normal
            return {
                "total": len(items),
                "interrumpido": len(interrumpido),
                "restringido": len(restringido),
                "items": items[:5],
                "source": "sutran",
                "label": "SUTRAN Vías",
                "color": "#a855f7",
            }
        except Exception:
            return {"total": 0, "source": "sutran", "items": [], "error": True}

    with ThreadPoolExecutor(max_workers=6) as ex:
        futures = {
            ex.submit(fetch_bomberos): "bomberos",
            ex.submit(fetch_sismos): "sismos",
            ex.submit(fetch_tsunamis): "tsunamis",
            ex.submit(fetch_noticias): "noticias",
            ex.submit(fetch_militares): "militares",
            ex.submit(fetch_sutran): "sutran",
        }
        results = {}
        for future in as_completed(futures):
            key = futures[future]
            try:
                results[key] = future.result()
            except Exception:
                results[key] = {"total": 0, "items": [], "error": True, "source": key}

    total_general = sum(r.get("total", 0) for r in results.values() if not r.get("error"))

    return {
        "fuentes": results,
        "total_general": total_general,
        "fecha_desde": fecha_desde,
        "fecha_hasta": fecha_hasta,
    }
