import logging
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from app.utils.time_utils import utcnow
import random
import uuid
import feedparser
import requests
from bs4 import BeautifulSoup

from app.models.raw_item import RawItem
from app.core.kafka_producer import produce
from app.core.config import settings
from app.core.metrics import metrics
from app.core.tracing import inject_trace_context_as_kafka_headers, start_span
from app.services import scrapers
from app.utils.content_hash import compute_content_hash

logger = logging.getLogger(__name__)

# Datos simulados (Perú) - Realistas
TITLES = [
    "Protesta en Villa El Salvador por alza de precios de alimentos",
    "Actividad sospechosa reportada en el puerto del Callao",
    "Bloqueo de vía en San Juan de Miraflores por pobladores",
    "Incidentes menores en El Cusco durante manifestación",
    "Incremento de disturbios en Arequipa centro",
    "Huelga de transportistas en La Oroya",
    "Enfrentamientos en Piura entre pobladores y policía",
    "Marcha pacífica en el Centro de Lima",
    "Bloqueos en la carretera Panamericana Sur cerca de Ica",
    "Manifestación en la Plaza de Armas de Trujillo",
]

CONTENTS = [
    "Ciudadanos de Villa El Salvador bloquean la avenida separadora en protesta por el alza de precios de la canasta básica. La policía ha llegado al lugar.",
    "Autoridades del Callao investigan actividad inusual en el área portuaria. Se reporta presencia de grupos desconocidos.",
    "Pobladores de San Juan de Miraflores mantienen bloqueado el cruce de la Panamericana Sur exigiendo soluciones a problemas de servicios básicos.",
    "Durante una manifestación en El Cusco se registraron incidentes menores entre participantes y fuerzas del orden. No se reportan heridos.",
    "Se ha detectado un incremento en los disturbios en el centro de Arequipa, con quemas de neumáticos y bloqueos parciales.",
    "Transportistas en La Oroya han iniciado una huelga indefinida exigiendo mejores condiciones laborales y reducción de peajes.",
    "En Piura, pobladores se enfrentaron con la policía durante una protesta por la falta de servicios de agua potable.",
    "Cientos de personas marchan pacíficamente por el Centro de Lima exigiendo reformas políticas y lucha contra la corrupción.",
    "Reportan bloqueos en la carretera Panamericana Sur, cerca de Ica, por pobladores que exigen atención inmediata a sus demandas.",
    "Una gran marcha se concentra en la Plaza de Armas de Trujillo, con participación de diversos colectivos sociales.",
]

SOURCES = ["RPP_Noticias", "La_Republica", "El_Comercio", "Andina", "Peru21", "Gestion", "Exitosa"]

# Fuentes reales Perú
RSS_FEEDS_PERU = [
    "https://rpp.pe/rss",
    "https://larepublica.pe/rss",
    "https://elcomercio.pe/rss",
    "https://andina.pe/rss",
    "https://peru21.pe/rss",
    "https://gestion.pe/rss",
    "https://exitosanoticias.pe/rss",
    "https://diariocorreo.pe/rss",
    "https://ojo.pe/rss",
    "https://panamericana.pe/rss",
    "https://tvperu.gob.pe/rss",
    "https://latina.pe/rss",
]

KEYWORDS_PERU = [
    "perú", "lima", "callao", "cusco", "arequipa", "trujillo",
    "protesta", "huelga", "bloqueo", "disturbios", "manifestación",
    "minería", "gobierno", "congreso", "seguridad", "delito",
    "corrupción", "inflación", "crisis", "conflicto", "social",
]

def generate_demo_items(n: int = 10):
    items = []
    now = utcnow()
    for i in range(n):
        items.append({
            "title": random.choice(TITLES),
            "content": random.choice(CONTENTS),
            "url": f"https://demo.source/{i}",
            "source": random.choice(SOURCES),
            "published_at": now - timedelta(minutes=random.randint(0, 300)),
        })
    return items

def save_items(db: Session, items: list[dict]):
    objs = []
    for item in items:
        trace_id = str(uuid.uuid4())
        content_hash = compute_content_hash(item, "title", "content", "source")
        obj = RawItem(
            **item,
            content_hash=content_hash,
            pipeline_trace_id=trace_id,
        )
        db.add(obj)
        objs.append(obj)
    db.commit()
    for o in objs:
        db.refresh(o)
    return objs

def fetch_rss_peru():
    items = []
    for url in RSS_FEEDS_PERU:
        try:
            # Descarga con timeout: feedparser.parse(url) no tenía límite y un feed colgado bloqueaba la ingesta.
            feed = feedparser.parse(requests.get(url, timeout=(5, 10)).content)
            for entry in feed.entries:
                published = utcnow()
                if hasattr(entry, "published_parsed") and entry.published_parsed:
                    try:
                        published = datetime(*entry.published_parsed[:6])
                    except Exception:
                        pass
                items.append({
                    "title": entry.get("title", ""),
                    "content": entry.get("summary", ""),
                    "url": entry.get("link", ""),
                    "source": f"RSS_{url.split('/')[2].replace('www.', '')}",
                    "published_at": published,
                })
        except Exception as e:
            logger.warning("Error RSS %s: %s", url, e)
    return items

def scrape_rpp():
    items = []
    try:
        url = "https://rpp.pe"
        html = requests.get(url, timeout=10).text
        soup = BeautifulSoup(html, "html.parser")
        for article in soup.select("article, div.news-item, h3 a")[:10]:
            title = article.get_text(strip=True)
            if title:
                items.append({
                    "title": title[:200],
                    "content": title,
                    "url": url,
                    "source": "RPP_Web",
                    "published_at": utcnow(),
                })
    except Exception as e:
        logger.warning("Error scraping RPP: %s", e)
    return items

def _content_needs_enrichment(item: dict) -> bool:
    if not item.get("url") or "demo.source" in item["url"]:
        return False
    content = item.get("content", "") or ""
    return len(content) < 300

def enrich_with_full_content(items: list[dict]) -> list[dict]:
    if not settings.CONTENT_ENRICHMENT_ENABLED:
        return items

    try:
        import trafilatura
    except ImportError:
        logger.warning("trafilatura not installed, skipping content enrichment")
        return items

    enriched_count = 0
    to_enrich = [i for i in items if _content_needs_enrichment(i)][:settings.CONTENT_ENRICHMENT_MAX_ITEMS]

    for item in to_enrich:
        try:
            downloaded = trafilatura.fetch_url(item["url"])
            if downloaded:
                text = trafilatura.extract(downloaded)
                if text and len(text) > len(item.get("content", "")):
                    item["content"] = text
                    enriched_count += 1
        except Exception as e:
            logger.warning("Error fetching %s: %s", item['url'], e)

    if enriched_count:
        logger.info("Full content extracted for %s/%s items", enriched_count, len(to_enrich))
    return items

def filter_peru(items):
    return [
        item for item in items
        if any(kw in f"{item['title']} {item['content']}".lower() for kw in KEYWORDS_PERU)
    ]

def fetch_newsapi() -> list[dict]:
    if not settings.NEWSAPI_API_KEY:
        return []
    items = []
    try:
        url = "https://newsapi.org/v2/everything"
        params = {
            "q": "Perú",
            "language": "es",
            "sortBy": "publishedAt",
            "pageSize": 20,
            "apiKey": settings.NEWSAPI_API_KEY,
        }
        resp = requests.get(url, params=params, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        for article in data.get("articles", []):
            source_name = article.get("source", {}).get("name", "unknown")
            published = utcnow()
            if article.get("publishedAt"):
                try:
                    published = datetime.fromisoformat(article["publishedAt"].replace("Z", "+00:00"))
                except Exception:
                    pass
            items.append({
                "title": article.get("title", ""),
                "content": article.get("description", "") or article.get("content", "") or "",
                "url": article.get("url", ""),
                "source": f"NewsAPI_{source_name}",
                "published_at": published,
            })
        logger.info("NewsAPI: %s articles fetched", len(items))
    except Exception as e:
        logger.warning("NewsAPI error: %s", e)
    return items

def fetch_gnews() -> list[dict]:
    if not settings.GNEWS_API_KEY:
        return []
    items = []
    try:
        url = "https://gnews.io/api/v4/search"
        params = {
            "q": "Perú",
            "lang": "es",
            "country": "pe",
            "max": 20,
            "apikey": settings.GNEWS_API_KEY,
        }
        resp = requests.get(url, params=params, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        for article in data.get("articles", []):
            published = utcnow()
            if article.get("publishedAt"):
                try:
                    published = datetime.fromisoformat(article["publishedAt"].replace("Z", "+00:00"))
                except Exception:
                    pass
            items.append({
                "title": article.get("title", ""),
                "content": article.get("description", "") or "",
                "url": article.get("url", ""),
                "source": f"GNews_{article.get('source', {}).get('name', 'unknown')}",
                "published_at": published,
            })
        logger.info("GNews: %s articles fetched", len(items))
    except Exception as e:
        logger.warning("GNews error: %s", e)
    return items

def fetch_google_news_peru() -> list[dict]:
    items = []
    try:
        from app.services.noticias_service import fetch_noticias
        noticias = fetch_noticias()
        for n in noticias:
            items.append({
                "title": n.get("titulo", ""),
                "content": n.get("descripcion", ""),
                "url": n.get("enlace", ""),
                "source": f"GoogleNews_{n.get('fuente', 'unknown')}",
                "published_at": datetime.fromisoformat(n["publicado"]) if isinstance(n.get("publicado"), str) else utcnow(),
            })
        if items:
            logger.info("GoogleNews: %s articles fetched", len(items))
    except Exception as e:
        logger.warning("GoogleNews error: %s", e)
    return items

def ingest_real_to_kafka():
    items = []
    items += fetch_rss_peru()
    items += scrape_rpp()
    items += fetch_newsapi()
    items += fetch_gnews()
    items += fetch_google_news_peru()
    try:
        scraped = scrapers.scrape_all_sites(
            max_items=settings.SCRAPER_MAX_ITEMS_PER_SITE,
            timeout=settings.SCRAPER_TIMEOUT,
        )
        items += scraped
    except Exception as e:
        logger.error("Scraper error: %s", e)

    items = enrich_with_full_content(items)
    filtered = filter_peru(items)
    for item in filtered:
        item["pipeline_trace_id"] = str(uuid.uuid4())
        item["content_hash"] = compute_content_hash(item, "title", "content", "source")
        # Si esta función corre dentro de una request HTTP (POST /raw-items/ingest-real),
        # este span se abre como hijo real del span de esa request (contexto activo
        # de OTel ya propagado por la auto-instrumentación de FastAPI). Si corre desde
        # el scheduler (sin request HTTP), este span queda como su propio root span.
        with start_span(
            "pipeline.ingestion.process_item",
            **{
                "pipeline.trace_id": item["pipeline_trace_id"],
                "pipeline.stage": "ingestion",
                "raw_item.source": item.get("source"),
            },
        ):
            outgoing_headers = inject_trace_context_as_kafka_headers()
            success = produce("raw_items", item, headers=outgoing_headers)
            metrics.record_pipeline("ingestion", success=success)
    return {"status": "ok", "total_collected": len(items), "sent_to_kafka": len(filtered)}