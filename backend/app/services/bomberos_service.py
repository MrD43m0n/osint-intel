import re
import requests
from bs4 import BeautifulSoup

from app.core.source_cache import TTL_FAST, source_cached

BASE_URL = "https://sgonorte.bomberosperu.gob.pe"
SCRAPE_URL = f"{BASE_URL}/24horas/"

TIMEOUT = 15  # CON-7: antes 20 s; un endpoint colgado ya no acumula hilos tanto tiempo.

COLOR_MAP = {
    "#1565C0": "Emergencia Médica",
    "#E65100": "Accidente Vehicular",
    "#D32F2F": "Incendio",
    "#757575": "Materiales Peligrosos",
    "#FFD600": "Rescate",
    "#40C4FF": "Servicio Especial",
}


def _parse_coords(text: str):
    match = re.search(r'\(([-\d.]+),([-\d.]+)\)', text)
    if match:
        lat, lng = float(match.group(1)), float(match.group(2))
        if abs(lat) > 0 or abs(lng) > 0:
            return lat, lng
    return None, None


def _parse_direction(text: str):
    text = re.sub(r'\s+', ' ', text).strip()
    text = re.sub(r'\([-\d.]+,[-\d.]+\)', '', text).strip()
    text = re.sub(r'\s+Nro\.\s*[\d]*', '', text).strip()
    parts = text.split(' - ')
    if len(parts) >= 2:
        direction = ' - '.join(parts[:-1]).strip()
        district = parts[-1].strip()
    else:
        direction = text
        district = ""
    return direction, district


def _parse_emergency_type(style_str: str) -> str:
    match = re.search(r'color:\s*(#[0-9A-Fa-f]+)', style_str or "")
    if match:
        return COLOR_MAP.get(match.group(1).upper(), "Otro")
    return "Otro"


@source_cached("bomberos.incidents", ttl=TTL_FAST)
def fetch_incidents(criterio: str = "") -> list:
    params = {}
    if criterio:
        params["criterio"] = criterio

    resp = requests.get(SCRAPE_URL, params=params, timeout=TIMEOUT)
    resp.encoding = "utf-8"
    soup = BeautifulSoup(resp.text, "html.parser")

    incidents = []
    table = soup.select_one("table.table")
    if not table:
        return incidents

    rows = table.select("tbody tr")
    for row in rows:
        cols = row.select("td")
        if len(cols) < 7:
            continue

        num_parte = cols[0].get_text(strip=True)
        fecha_str = cols[1].get_text(strip=True)
        dir_html = str(cols[2])
        tipo_cell = cols[3]
        estado_str = cols[4].get_text(strip=True)

        maquinas = [li.get_text(strip=True) for li in cols[5].select("li")]

        has_map_btn = bool(cols[6].select_one("button"))

        raw_dir = cols[2].get_text(" ", strip=True)
        lat, lng = _parse_coords(dir_html)
        direction, district = _parse_direction(raw_dir)

        tipo_style = tipo_cell.select_one("i[style]")
        tipo_color = tipo_style.get("style", "") if tipo_style else ""
        tipo_text = tipo_cell.get_text(" ", strip=True)
        emergency_type = _parse_emergency_type(tipo_color)
        emergency_detail = tipo_text

        status = "ATENDIENDO" if "ATENDIENDO" in estado_str else "CERRADO"

        incidents.append({
            "id": num_parte,
            "fecha": fecha_str,
            "direccion": direction,
            "distrito": district,
            "lat": lat,
            "lng": lng,
            "tipo": emergency_type,
            "detalle": emergency_detail,
            "estado": status,
            "maquinas": maquinas,
            "tiene_mapa": has_map_btn,
        })

    return incidents


def fetch_vehicle_summary(num_parte: str) -> list:
    url = f"{BASE_URL}/24horas/Home/GetResume"
    try:
        resp = requests.get(url, params={"numeroparte": num_parte}, timeout=TIMEOUT)
        return resp.json()
    except Exception:
        return []


def fetch_incident_detail_map(num_parte: str) -> dict:
    url = f"{BASE_URL}/24horas/Home/Map"
    try:
        resp = requests.get(url, params={"numparte": num_parte}, timeout=TIMEOUT)
        soup = BeautifulSoup(resp.text, "html.parser")
        scripts = soup.find_all("script")
        map_data = {}
        for script in scripts:
            text = script.string or ""
            lat_match = re.search(r'setView\(\[([-\d.]+),\s*([-\d.]+)\]', text)
            if lat_match:
                map_data["lat"] = float(lat_match.group(1))
                map_data["lng"] = float(lat_match.group(2))
            marker_match = re.search(r'L\.marker\(\[([-\d.]+),\s*([-\d.]+)\]', text)
            if marker_match and "lat" not in map_data:
                map_data["lat"] = float(marker_match.group(1))
                map_data["lng"] = float(marker_match.group(2))
            stations = re.findall(r'L\.marker\(\[([-\d.]+),\s*([-\d.]+)\],\s*\{[^}]*title:\s*\'([^\']+)\'', text)
            if stations:
                map_data["estaciones"] = [
                    {"lat": float(s[0]), "lng": float(s[1]), "nombre": s[2]}
                    for s in stations
                ]
                break
        map_data["numparte"] = num_parte
        return map_data
    except Exception:
        return {"numparte": num_parte}
