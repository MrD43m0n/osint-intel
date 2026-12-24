import logging
import feedparser
import requests
from datetime import datetime
from typing import Optional

from app.core.source_cache import TTL_SLOW, source_cached

logger = logging.getLogger(__name__)

TIMEOUT = 15  # CON-7: antes 20 s; un endpoint colgado ya no acumula hilos tanto tiempo.
USER_AGENT = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"

GOOGLE_NEWS_PERU_RSS = (
    "https://news.google.com/rss/topics/"
    "CAAqKAgKIiJDQkFTRXdvSkwyMHZNREUyZDNwM0VnWmxjeTAwTVRrb0FBUAE"
    "?hl=es-419&gl=PE&ceid=PE:es-419"
)

ALTO_VALOR_KEYWORDS: dict[str, int] = {
    "sicario": 50, "asesinato": 50, "balazos": 50, "homicidio": 50,
    "asesinaron": 50, "asesinó": 50, "muerto": 40, "muerte": 40,
    "víctima": 30, "fallecido": 30, "cadáver": 40,
    "feminicidio": 55, "violación": 45, "violencia": 30,
    "delincuencia": 30, "crimen": 35, "criminal": 35,
    "robo": 25, "asalto": 25, "extorsión": 30, "secuestro": 40,
    "corrupción": 35, "congreso": 20, "denuncia": 20,
    "fiscalía": 20, "investigación": 15, "condenado": 20,
    "sentencia": 15, "prisión": 20, "cárcel": 20,
    "terremoto": 45, "tsunami": 50, "inundación": 35,
    "sismo": 20, "alarma": 25, "alerta": 25,
    "incendio": 30, "emergencia": 25, "desastre": 40,
    "accidente": 25, "derrumbe": 30, "huaico": 35,
    "erupción": 45, "volcán": 40,
    "crisis": 20, "renuncia": 20, "destitución": 25,
    "intervención": 15, "allanamiento": 25,
    "narcotráfico": 40, "droga": 30, "incautan": 25,
    "contaminación": 20, "derrame": 30,
    "explotación": 20, "minera": 15,
    "corte": 10, "suspensión": 15, "paro": 20,
    "escándalo": 25, "fraude": 30, "malversación": 30,
}


def _compute_valor(titulo: str, descripcion: str) -> int:
    texto = (titulo + " " + descripcion).lower()
    score = 0
    for kw, pts in ALTO_VALOR_KEYWORDS.items():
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


def _extraer_titulo_limpio(entry) -> str:
    title = getattr(entry, "title", "")
    if " - " in title:
        parts = title.rsplit(" - ", 1)
        if len(parts) == 2 and len(parts[1]) < 60:
            return parts[0].strip()
    return title


def _parse_feed(url: str):
    try:
        resp = requests.get(url, timeout=TIMEOUT, headers={"User-Agent": USER_AGENT})
        resp.raise_for_status()
        return feedparser.parse(resp.text)
    except Exception as e:
        logger.warning("Feed parse failed for %s: %s", url, e)
        return feedparser.parse("")


@source_cached("noticias.list", ttl=TTL_SLOW)
def fetch_noticias(
    fuente: Optional[str] = None,
    valor_min: int = 0,
    desde: Optional[str] = None,
    hasta: Optional[str] = None,
    busqueda: Optional[str] = None,
) -> list[dict]:
    try:
        feed = _parse_feed(GOOGLE_NEWS_PERU_RSS)
    except Exception as e:
        logger.warning("fetch_noticias failed: %s", e)
        return []
    results = []

    for entry in feed.entries:
        titulo = _extraer_titulo_limpio(entry)
        fuente_name = _extraer_fuente(entry)
        descripcion = getattr(entry, "summary", "")
        published = getattr(entry, "published", "")
        link = getattr(entry, "link", "")
        guid = getattr(entry, "id", link)

        if fuente and fuente.lower() not in fuente_name.lower():
            continue
        if busqueda:
            q = busqueda.lower()
            if q not in titulo.lower() and q not in descripcion.lower():
                continue

        valor = _compute_valor(titulo, descripcion)
        if valor < valor_min:
            continue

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

        if desde and pub_dt and pub_dt[:10] < desde:
            continue
        if hasta and pub_dt and pub_dt[:10] > hasta:
            continue

        results.append({
            "id": guid,
            "titulo": titulo,
            "fuente": fuente_name,
            "descripcion": descripcion[:500] if descripcion else "",
            "publicado": pub_dt or published,
            "enlace": link,
            "valor": valor,
            "etiquetas": _extraer_etiquetas(titulo, descripcion),
        })

    results.sort(key=lambda x: (x["valor"], x.get("publicado", "")), reverse=True)
    return results


def _extraer_etiquetas(titulo: str, descripcion: str) -> list[str]:
    texto = (titulo + " " + descripcion).lower()
    etiquetas = []
    categorias = {
        "Crimen": ["sicario", "asesinato", "homicidio", "balazos", "crimen", "violencia"],
        "Desastre": ["terremoto", "tsunami", "inundación", "incendio", "desastre", "huaico"],
        "Política": ["congreso", "corrupción", "fiscalía", "denuncia", "renuncia"],
        "Narcotráfico": ["narcotráfico", "droga", "incautan"],
        "Accidente": ["accidente", "derrumbe", "emergencia"],
        "Salud": ["salud", "hospital", "epidemia"],
    }
    for cat, kws in categorias.items():
        if any(kw in texto for kw in kws):
            etiquetas.append(cat)
    return etiquetas


@source_cached("noticias.fuentes", ttl=TTL_SLOW)
def fetch_fuentes() -> list[str]:
    try:
        feed = _parse_feed(GOOGLE_NEWS_PERU_RSS)
    except Exception as e:
        logger.warning("fetch_fuentes failed: %s", e)
        return []
    fuentes = set()
    for entry in feed.entries:
        name = _extraer_fuente(entry)
        if name:
            fuentes.add(name)
    return sorted(fuentes)
