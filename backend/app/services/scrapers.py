import logging
import random
import requests
from bs4 import BeautifulSoup

from app.utils.time_utils import utcnow
from typing import Optional
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

logger = logging.getLogger(__name__)

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_5) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Safari/605.1.15",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:127.0) Gecko/20100101 Firefox/127.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14.5; rv:127.0) Gecko/20100101 Firefox/127.0",
]

SITE_CONFIGS = [
    {
        "name": "El_Comercio",
        "url": "https://elcomercio.pe",
        "selectors": ["h2 a[href]", "h3 a[href]", "article a[href]"],
    },
    {
        "name": "La_Republica",
        "url": "https://larepublica.pe",
        "selectors": ["h2 a[href]", "h3 a[href]", ".news-item a[href]"],
    },
    {
        "name": "Peru21",
        "url": "https://peru21.pe",
        "selectors": ["h2 a[href]", "h3 a[href]", "article a[href]"],
    },
    {
        "name": "Gestion",
        "url": "https://gestion.pe",
        "selectors": ["h2 a[href]", "h3 a[href]", ".story a[href]"],
    },
    {
        "name": "Exitosa",
        "url": "https://exitosanoticias.pe",
        "selectors": ["h2 a[href]", "h3 a[href]", ".noticia a[href]"],
    },
    {
        "name": "Diario_Correo",
        "url": "https://diariocorreo.pe",
        "selectors": ["h2 a[href]", "h3 a[href]", "article a[href]"],
    },
    {
        "name": "Ojo",
        "url": "https://ojo.pe",
        "selectors": ["h2 a[href]", "h3 a[href]", ".nota a[href]"],
    },
    {
        "name": "Panamericana",
        "url": "https://panamericana.pe",
        "selectors": ["h2 a[href]", "h3 a[href]", "article a[href]", ".noticia-title a"],
    },
    {
        "name": "TVPeru",
        "url": "https://tvperu.gob.pe",
        "selectors": ["h2 a[href]", "h3 a[href]", ".title a", ".card-title a"],
    },
    {
        "name": "Latina",
        "url": "https://latina.pe",
        "selectors": ["h2 a[href]", "h3 a[href]", "article a[href]", ".entry-title a"],
    },
]

def _random_agent() -> str:
    return random.choice(USER_AGENTS)

def _is_internal(href: str, domain: str) -> bool:
    if not href:
        return False
    if href.startswith("/"):
        return True
    return domain in href.lower()

@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=10),
    retry=retry_if_exception_type((requests.ConnectionError, requests.Timeout)),
)
def _fetch_html(url: str, timeout: int) -> Optional[str]:
    headers = {"User-Agent": _random_agent()}
    resp = requests.get(url, headers=headers, timeout=timeout)
    resp.raise_for_status()
    return resp.text

def _scrape_site(config: dict, max_items: int, timeout: int) -> list[dict]:
    html = _fetch_html(config["url"], timeout)
    if not html:
        return []

    soup = BeautifulSoup(html, "html.parser")
    seen_urls: set[str] = set()
    items: list[dict] = []
    domain = config["url"].replace("https://", "").replace("http://", "").split("/")[0]

    for selector in config["selectors"]:
        for tag in soup.select(selector):
            if len(items) >= max_items:
                break
            href = tag.get("href", "")
            title = tag.get_text(strip=True)
            if not title or len(title) < 15:
                continue

            full_url = href if href.startswith("http") else f"{config['url']}{href}" if href.startswith("/") else href

            if not _is_internal(full_url, domain):
                continue
            if full_url in seen_urls:
                continue
            seen_urls.add(full_url)

            items.append({
                "title": title[:300],
                "content": title,
                "url": full_url,
                "source": f"Scraper_{config['name']}",
                "published_at": utcnow(),
            })

        if len(items) >= max_items:
            break

    return items

def scrape_site(name: str, max_items: int = 10, timeout: int = 15) -> list[dict]:
    for cfg in SITE_CONFIGS:
        if cfg["name"].lower() == name.lower():
            return _scrape_site(cfg, max_items, timeout)
    return []

def scrape_all_sites(max_items: int = 5, timeout: int = 15) -> list[dict]:
    all_items: list[dict] = []
    for cfg in SITE_CONFIGS:
        try:
            items = _scrape_site(cfg, max_items, timeout)
            logger.info("Scraper %s: %s items", cfg['name'], len(items))
            all_items.extend(items)
        except Exception as e:
            logger.error("Error scraping %s: %s", cfg['name'], e)
    return all_items
