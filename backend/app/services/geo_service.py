import re
import logging

logger = logging.getLogger(__name__)


PERU_DISTRICTS = {
    "miraflores", "san isidro", "barranco", "santiago de surco", "surquillo",
    "san borja", "la molina", "san miguel", "pueblo libre", "magdalena del mar",
    "jesús maría", "lince", "breña", "rimac", "el agustino", "san martín de porres",
    "comas", "independencia", "los olivos", "carabayllo", "puente piedra",
    "ventanilla", "mi perú", "callao", "la perla", "la punta", "carmen de la legua",
    "bellavista", "san juan de miraflores", "villa el salvador", "villa maría del triunfo",
    "san juan de lurigancho", "ate", "chaclacayo", "lurigancho", "cieneguilla",
    "pachacamac", "san bartolo", "santa maría del mar", "punta hermosa", "punta negra",
    "san bartolo", "santa rosa", "ancón", "santa anita", "el porvenir", "trujillo",
    "víctor larco", "huanchaco", "moche", "salaverry", "laredo", "florencia de mora",
    "la esperanza", "wánchaq", "cusco", "santiago", "san jerónimo", "san sebastián",
    "paucarpata", "cayma", "cerro colorado", "yanahuara", "sachaaca", "arequipa",
    "juliaca", "san román", "puno", "chiclayo", "josé leonardo ortiz", "la victoria",
    "pimentel", "reque", "monsefú", "piura", "castilla", "catacaos", "veintiséis de octubre",
    "chimbote", "nuevo chimbote", "ica", "chincha", "pisco", "huancayo", "el tambo",
    "chilca", "tacna", "iquitos", "belén", "punchana", "san juan bautista",
    "huaraz", "ayacucho", "abancay", "moquegua", "tumbes", "cajamarca", "huánuco",
}

PERU_HIGHWAYS = {
    "carretera central", "panamericana norte", "panamericana sur",
    "carretera marginal", "vía los libertadores", "carretera fernando belaunde",
    "carretera interoceánica", "carretera longitudinal de la sierra",
    "vía de evitamiento", "carretera almantayo", "carretera cusco-puno",
    "carretera lima-canta", "carretera lima-huacho", "carretera lima-cañete",
    "autopista del sol", "carretera pativilca-huaraz", "carretera chacas-casma",
}

PERU_MILITARY_BASES = {
    "cuartel general del ejército", "base aérea las palmas", "base naval del callao",
    "cuartel montes", "cuartel barbones", "base contra el terrorismo mazamari",
    "base antinarcóticos san martín", "comandancia general del ejército",
    "institución militar de socorro", "fuerte mariscal castilla",
    "fuerte de la frontera perú-ecuador", "base aérea de chiclayo",
    "base aérea de piura", "base naval de punta sal", "base naval de paita",
    "batalor de infantería de punta bombón", "cuartel militar de toquepala",
}

PERU_GOV_INSTITUTIONS = {
    "palacio de gobierno", "congreso de la república", "ministerio de defensa",
    "ministerio del interior", "ministerio de justicia", "ministerio de relaciones exteriores",
    "ministerio de salud", "ministerio de educación", "ministerio de transporte",
    "ministerio de energía y minas", "ministerio de agricultura", "ministerio de la producción",
    "poder judicial", "ministerio público", "defensoría del pueblo",
    "contraloría general", "banco central de reserva", "superintendencia de banca",
    "indecopi", "sunat", "reniec", "municipalidad de lima", "gobierno regional",
    "policía nacional del perú", "fuerzas armadas", "indecision",
}

PERU_GEO_TYPES = {
    "aeropuerto": "airport", "terminal": "bus_station", "hospital": "hospital",
    "comisaría": "police_station", "estación": "station", "puerto": "port",
    "mercado": "market", "plaza": "square", "parque": "park",
    "embajada": "embassy", "iglesia": "church", "colegio": "school",
    "universidad": "university", "banco": "bank", "centro comercial": "mall",
}


def extract_peru_named_entities(text: str) -> dict:
    if not text:
        return {"PER": [], "ROAD": [], "ORG": [], "LOCATION_TYPE": []}

    peru_entities = {"PER": [], "ROAD": [], "ORG": [], "LOCATION_TYPE": []}
    lower = text.lower()

    for district in PERU_DISTRICTS:
        if district in lower:
            if district not in peru_entities["PER"]:
                peru_entities["PER"].append(district.title())

    for highway in PERU_HIGHWAYS:
        if highway in lower:
            if highway not in peru_entities["ROAD"]:
                peru_entities["ROAD"].append(highway.title())

    for base in PERU_MILITARY_BASES:
        if base in lower:
            if base not in peru_entities["ORG"]:
                peru_entities["ORG"].append(base.title())

    for inst in PERU_GOV_INSTITUTIONS:
        if inst in lower:
            if inst not in peru_entities["ORG"]:
                peru_entities["ORG"].append(inst.title())

    geo_pattern = re.compile(
        r'\b((?:aeropuerto|terminal|hospital|comisaría|comisaria|estación|estacion|'
        r'puerto|mercado|plaza|parque|embajada|iglesia|colegio|universidad|banco|'
        r'centro comercial)\s+(?:internacional\s+)?(?:\w+\s?){1,4})',
        re.IGNORECASE
    )
    for match in geo_pattern.finditer(text):
        phrase = match.group(1).strip()
        for geo_word, geo_type in PERU_GEO_TYPES.items():
            if geo_word in phrase.lower():
                entry = f"{phrase.title()} ({geo_type})"
                if entry not in peru_entities["LOCATION_TYPE"]:
                    peru_entities["LOCATION_TYPE"].append(entry)
                break

    return peru_entities


def extract_impact(text: str) -> dict:
    if not text:
        return {"fatalities": 0, "injuries": 0, "material_damage": False}

    fatalities = 0
    injuries = 0
    material_damage = False
    detection = {"fatalities": False, "injuries": False, "damage": False}

    fat_patterns = [
        r'(\d+)\s*(?:muertos?|fallecidos?|víctima[s]?\s*mortales|decesos?|fallecimiento)',
        r'(?:muertos?|fallecidos?)\s*:?\s*(\d+)',
        r'(\d+)\s*personas?\s*(?:fallecieron|murieron|perdieron\s+la\s+vida)',
    ]
    for pat in fat_patterns:
        m = re.search(pat, text, re.IGNORECASE)
        if m:
            fatalities = int(m.group(1))
            detection["fatalities"] = True
            break

    inj_patterns = [
        r'(\d+)\s*(?:heridos?|lesionados?|damnificados?)',
        r'(?:heridos?|lesionados?)\s*:?\s*(\d+)',
        r'(\d+)\s*personas?\s*(?:heridas?|lesionadas?)',
    ]
    for pat in inj_patterns:
        m = re.search(pat, text, re.IGNORECASE)
        if m:
            injuries = int(m.group(1))
            detection["injuries"] = True
            break

    damage_kw = [
        r'daños?\s*materiales?', r'destrucción\s*(?:total|parcial)?',
        r'colapso\s*(?:de|del|de\s+la)', r'derrumb\w+', r'inundación',
        r'incendio', r'explosión', r'deslizamiento',
        r'pérdidas?\s*(?:económic|material)', r'afectó',
    ]
    for pat in damage_kw:
        if re.search(pat, text, re.IGNORECASE):
            material_damage = True
            detection["damage"] = True
            break

    return {
        "fatalities": fatalities,
        "injuries": injuries,
        "material_damage": material_damage,
        "detection": detection,
    }


def detect_rumor(text: str, sources: list[str] = None) -> dict:
    if not text:
        return {"is_rumor": False, "confidence": 0.0, "reasons": []}

    reasons = []
    lower = text.lower()
    rumor_indicators = [
        (r'\b(?:rumor|versión\s*no\s*confirmada|se\s*especula|presuntamente|supuestamente)\b', "Lenguaje especulativo"),
        (r'[!?]{2,}', "Signos de exclamación/interrogación excesivos"),
        (r'\b(?:urgente|último momento|rompemos|exclusiva|alerta)\b', "Sensacionalismo"),
        (r'\b(?:fuentes\s*no\s*confirmadas|sin\s*confirmar|no\s*confirmado)\b', "Falta de confirmación"),
        (r'\b(?:comparte|difunde|viral|repost|reenvía)\b', "Llamado a difusión"),
        (r'\b(?:no\s*lo\s*verás\s*en\s*|prohibido|silenciado|censurado)\b', "Narrativa conspirativa"),
        (r'\d{1,2}\.\d{3}\s*(?:veces|compartidos?|vistas?)', "Métricas infladas"),
    ]
    for pat, reason in rumor_indicators:
        if re.search(pat, lower):
            reasons.append(reason)

    if sources:
        source_lower = [s.lower() for s in sources]
        low_credibility = ["facebook", "twitter", "tiktok", "telegram", "whatsapp"]
        matches = sum(1 for s in source_lower if any(lc in s for lc in low_credibility))
        if matches >= 2:
            reasons.append(f"Múltiples fuentes de baja credibilidad ({matches})")

    is_rumor = len(reasons) >= 2
    confidence = min(0.1 + len(reasons) * 0.15, 0.9) if is_rumor else min(len(reasons) * 0.1, 0.3)

    return {
        "is_rumor": is_rumor,
        "confidence": round(confidence, 2),
        "reasons": reasons,
    }


def generate_summary(text: str, max_words: int = 50) -> str:
    if not text:
        return ""

    text.lower()
    sentences = re.split(r'[.!?]+', text)
    sentences = [s.strip() for s in sentences if s.strip()]

    if not sentences:
        return text[:max_words * 6]

    impact_keywords = [
        "muerto", "herido", "fallecido", "emergencia", "alerta", "incendio",
        "explosión", "terremoto", "inundación", "huaico", "deslizamiento",
        "accidente", "bloqueo", "protesta", "disturbio", "atentado",
        "secuestro", "asalto", "robo", "crimen", "asesinato",
    ]

    scored = []
    for i, sent in enumerate(sentences):
        sl = sent.lower()
        score = 0
        if i == 0:
            score += 2
        for kw in impact_keywords:
            if kw in sl:
                score += 1
        if len(sent) > 30 and len(sent) < 200:
            score += 0.5
        scored.append((score, sent))

    scored.sort(key=lambda x: x[0], reverse=True)
    selected = [s[1] for s in scored[:3]]

    summary = ". ".join(selected)
    words = summary.split()
    if len(words) > max_words:
        summary = " ".join(words[:max_words]) + "..."

    return summary


def extract_keywords(text: str, max_keywords: int = 10) -> list[str]:
    if not text:
        return []

    stopwords = {
        "el", "la", "los", "las", "un", "una", "unos", "unas", "en", "de", "que",
        "y", "a", "por", "con", "se", "del", "al", "su", "para", "es", "como",
        "más", "pero", "sus", "le", "ya", "este", "entre", "sin", "cada", "fue",
        "era", "han", "hay", "ser", "dos", "muy", "puede", "todo", "también",
        "sobre", "hasta", "este", "esta", "esto", "ese", "esa", "eso", "tuvo",
        "tiene", "sido", "dijo", "señaló", "informó", "expresó", "manifestó",
        "contó", "hizo", "tras", "luego", "además",
    }

    words = re.findall(r'\b[a-zA-ZáéíóúñÁÉÍÓÚÑ]{4,}\b', text.lower())
    word_freq = {}
    for w in words:
        if w not in stopwords:
            word_freq[w] = word_freq.get(w, 0) + 1

    sorted_words = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)
    return [w for w, f in sorted_words[:max_keywords]]


def operational_ranking(text: str) -> dict:
    if not text:
        return {"priority": "routine", "score": 0.0, "factors": []}

    factors = []
    score = 0.0
    lower = text.lower()

    high_priority = [
        "atentado", "ataque", "explosión", "incendio", "secuestro",
        "derrumbe", "huaico", "inundación", "terremoto", "sismo",
        "accidente aéreo", "accidente ferroviario", "fuga",
        "derrame", "colapso",
    ]
    medium_priority = [
        "protesta", "bloqueo", "disturbio", "paro", "accidente",
        "asalto", "robo", "crimen", "violencia", "amenaza",
    ]

    for kw in high_priority:
        if kw in lower:
            score += 0.4
            factors.append(f"palabra_clave_alta:{kw}")
            break

    for kw in medium_priority:
        if kw in lower:
            score += 0.2
            factors.append(f"palabra_clave_media:{kw}")
            break

    injured_match = re.search(r'(\d+)\s*(?:heridos|lesionados|damnificados)', lower)
    if injured_match:
        count = int(injured_match.group(1))
        if count >= 10:
            score += 0.3
            factors.append(f"heridos_masivos:{count}")
        elif count >= 3:
            score += 0.15
            factors.append(f"heridos:{count}")

    fatal_match = re.search(r'(\d+)\s*(?:muertos|fallecidos)', lower)
    if fatal_match:
        count = int(fatal_match.group(1))
        if count > 0:
            score += 0.4
            factors.append(f"fallecidos:{count}")

    if re.search(r'(?:colegio|escuela|hospital|mercado)', lower):
        score += 0.15
        factors.append("zona_sensible")

    if re.search(r'(?:urgente|inmediato|emergencia|crítico|crisis)', lower):
        score += 0.2
        factors.append("lenguaje_urgente")

    score = min(score, 1.0)

    if score >= 0.7:
        priority = "critico"
    elif score >= 0.4:
        priority = "alto"
    elif score >= 0.15:
        priority = "medio"
    else:
        priority = "rutina"

    return {"priority": priority, "score": round(score, 2), "factors": factors}
