import feedparser
import requests
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Optional

from app.core.source_cache import TTL_SLOW, source_cached

TIMEOUT = 15  # CON-7: antes 20 s; un endpoint colgado ya no acumula hilos tanto tiempo.
USER_AGENT = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"


def _parse_feed(url: str):
    resp = requests.get(url, timeout=TIMEOUT, headers={"User-Agent": USER_AGENT})
    resp.raise_for_status()
    return feedparser.parse(resp.text)


FUENTES_MILITARES = {
    "FAP": {
        "label": "Fuerza Aérea del Perú",
        "alias": ["fap"],
        "urls": [
            "https://news.google.com/rss/search?q=FAP&hl=es-419&gl=PE&ceid=PE:es-419",
            "https://news.google.com/rss/search?q=fuerza+a%C3%A9rea+del+per%C3%BA&hl=es-419&gl=PE&ceid=PE:es-419",
        ],
    },
    "Ejército": {
        "label": "Ejército del Perú",
        "alias": ["ejército", "ejercito"],
        "urls": [
            "https://news.google.com/rss/search?q=ej%C3%A9rcito+del+per%C3%BA&hl=es-419&gl=PE&ceid=PE:es-419",
        ],
    },
    "Marina": {
        "label": "Marina de Guerra del Perú",
        "alias": ["marina"],
        "urls": [
            "https://news.google.com/rss/search?q=marina+de+guerra+del+per%C3%BA&hl=es-419&gl=PE&ceid=PE:es-419",
        ],
    },
    "Mindef": {
        "label": "Ministerio de Defensa",
        "alias": ["mindef", "ministerio de defensa"],
        "urls": [
            "https://news.google.com/rss/search?q=mindef+peru&hl=es-419&gl=PE&ceid=PE:es-419",
            "https://news.google.com/rss/search?q=ministerio+de+defensa+del+per%C3%BA&hl=es-419&gl=PE&ceid=PE:es-419",
        ],
    },
    "CCFFAA": {
        "label": "Comando Conjunto FFAA",
        "alias": ["ccffaa", "comando conjunto", "fuerzas armadas"],
        "urls": [
            "https://news.google.com/rss/search?q=ccffaa+peru&hl=es-419&gl=PE&ceid=PE:es-419",
        ],
    },
}

MILITAR_KEYWORDS: dict[str, int] = {
    "FAP": 15, "fuerza aérea": 15, "avión": 10, "aeronave": 10,
    "caza": 15, "helicóptero": 10, "radar": 12, "base aérea": 15,
    "F-16": 20, "supersonico": 15, "ala fija": 10, "ala rotatoria": 10,
    "ejército": 15, "batallón": 15, "brigada": 12, "regimiento": 12,
    "división": 10, "blindado": 15, "tanque": 15, "artillería": 15,
    "infantería": 12, "comando": 10, "operativo militar": 15,
    "marina": 15, "naval": 15, "buque": 15, "fragata": 18,
    "corbeta": 18, "submarino": 20, "lancha": 10, "patrullera": 12,
    "puerto": 8, "base naval": 15, "combate naval": 15,
    "mindef": 12, "ministerio de defensa": 12, "defensa nacional": 10,
    "ccffaa": 15, "comando conjunto": 15, "estado mayor": 12,
    "fuerzas armadas": 10, "ffaa": 10, "militar": 8,
    "defensa": 5, "soberanía": 12, "territorial": 10,
    "ejercicio militar": 12, "maniobras": 12, "simulacro": 8,
    "arsenal": 15, "munición": 10, "armamento": 12,
    "contraterrorismo": 15, "narcotráfico": 15, "coca": 10,
    "minería ilegal": 12, "VRAEM": 15, "frontera": 10,
    "conflicto": 12, "tensión": 10, "amenaza": 12,
    "intervención": 10, "operación": 8, "patrullaje": 8,
    "adquisición": 12, "modernización": 12, "licitación": 10,
    "presupuesto": 8, "inversión": 8,
    "ascenso": 8, "nombramiento": 8, "comandante": 10,
    "general": 8, "almirante": 10, "coronel": 8,
    "héroe": 12, "condecoración": 10, "homenaje": 8,
    "caída": 15, "accidente aéreo": 20, "siniestro": 15,
    "derribo": 20, "atentado": 18, "emboscada": 18,
}

TODO_VALOR_KEYWORDS: dict[str, int] = {
    "sicario": 50, "asesinato": 50, "balazos": 50, "homicidio": 50,
    "muerto": 40, "fallecido": 30, "víctima": 25,
    "terremoto": 45, "tsunami": 50, "inundación": 35,
    "alarma": 25, "alerta": 25, "emergencia": 25,
    "corrupción": 35, "denuncia": 20, "investigación": 15,
    "crisis": 20, "escándalo": 25, "renuncia": 20,
}


def _compute_valor(titulo: str, descripcion: str) -> int:
    texto = (titulo + " " + descripcion).lower()
    score = 0
    for kw, pts in MILITAR_KEYWORDS.items():
        if kw in texto:
            score += pts
    for kw, pts in TODO_VALOR_KEYWORDS.items():
        if kw in texto:
            score += pts
    return score


def _extraer_fuente(entry) -> str:
    src = getattr(entry, "source", None)
    if src:
        val = getattr(src, "title", None) or getattr(src, "value", None)
        if val:
            return val
    title = getattr(entry, "title", "")
    if " - " in title:
        return title.split(" - ")[-1].strip()
    return ""


def _extraer_titulo(entry) -> str:
    title = getattr(entry, "title", "")
    if " - " in title:
        parts = title.rsplit(" - ", 1)
        if len(parts) == 2 and len(parts[1]) < 60:
            return parts[0].strip()
    return title


def _asignar_rama(titulo: str, descripcion: str, rama_origen: str) -> list[str]:
    texto = (titulo + " " + descripcion).lower()
    ramas = [rama_origen]
    for key, info in FUENTES_MILITARES.items():
        if key == rama_origen:
            continue
        if any(alias in texto for alias in info["alias"]):
            ramas.append(key)
    return ramas


def _fetch_feed(args: tuple) -> list[dict]:
    name, url = args
    feed = _parse_feed(url)
    items = []
    for entry in feed.entries:
        titulo = _extraer_titulo(entry)
        desc = getattr(entry, "summary", "")
        published = getattr(entry, "published", "")
        link = getattr(entry, "link", "")
        guid = getattr(entry, "id", link)
        fuente_name = _extraer_fuente(entry)

        pub_dt = None
        if published:
            try:
                from email.utils import parsedate_to_datetime
                pub_dt = parsedate_to_datetime(published).isoformat()
            except Exception:
                try:
                    pub_dt = datetime.strptime(published, "%a, %d %b %Y %H:%M:%S %Z").isoformat()
                except Exception:
                    pub_dt = published

        valor = _compute_valor(titulo, desc)
        ramas = _asignar_rama(titulo, desc, name)

        items.append({
            "id": guid,
            "titulo": titulo,
            "fuente_original": fuente_name,
            "rama_principal": name,
            "ramas": ramas,
            "descripcion": desc[:500] if desc else "",
            "publicado": pub_dt or published,
            "enlace": link,
            "valor": valor,
        })
    return items


@source_cached("militares.all", ttl=TTL_SLOW)
def _fetch_all() -> list[dict]:
    """Todos los feeds militares (cacheado: son ~8 hilos de scraping, ~5 s). Los filtros y el
    resumen se calculan después sobre la caché."""
    tasks = []
    for rama, info in FUENTES_MILITARES.items():
        for url in info["urls"]:
            tasks.append((rama, url))

    all_items = []
    with ThreadPoolExecutor(max_workers=8) as ex:
        futures = {ex.submit(_fetch_feed, t): t for t in tasks}
        for future in as_completed(futures):
            try:
                all_items.extend(future.result())
            except Exception:
                pass
    return all_items


def _deduplicar(items: list[dict]) -> list[dict]:
    vistos = set()
    uniq = []
    for item in items:
        key = item["titulo"].lower().strip()[:80]
        if key not in vistos:
            vistos.add(key)
            uniq.append(item)
    return uniq


def fetch_noticias_militares(
    rama: Optional[str] = None,
    valor_min: int = 0,
    desde: Optional[str] = None,
    hasta: Optional[str] = None,
    busqueda: Optional[str] = None,
) -> list[dict]:
    raw = _fetch_all()
    items = _deduplicar(raw)

    results = []
    for item in items:
        if rama and rama != item["rama_principal"]:
            continue
        if busqueda:
            q = busqueda.lower()
            if q not in item["titulo"].lower() and q not in item["descripcion"].lower():
                continue
        if item["valor"] < valor_min:
            continue
        pub = item.get("publicado", "")
        if desde and pub and pub[:10] < desde:
            continue
        if hasta and pub and pub[:10] > hasta:
            continue
        results.append(item)

    results.sort(key=lambda x: (x["valor"], x.get("publicado", "")), reverse=True)
    return results


def fetch_resumen() -> dict:
    raw = _fetch_all()
    items = _deduplicar(raw)
    resumen = {}
    for item in items:
        rp = item["rama_principal"]
        if rp not in resumen:
            resumen[rp] = {"total": 0, "alto_valor": 0}
        resumen[rp]["total"] += 1
        if item["valor"] >= 50:
            resumen[rp]["alto_valor"] += 1
    return resumen
