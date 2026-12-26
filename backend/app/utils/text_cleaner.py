import re
import unicodedata


def normalize_for_match(text: str) -> str:
    """Minúsculas y sin tildes, para comparar palabras ("Rímac" y "rimac" son iguales)."""
    decomposed = unicodedata.normalize("NFKD", text or "")
    return "".join(c for c in decomposed if not unicodedata.combining(c)).lower()


def clean_text(text: str) -> str:
    """Limpia texto removiendo caracteres especiales y espacios extras."""
    if not text:
        return ""
    
    # Remove HTML tags
    text = re.sub(r'<[^>]+>', '', text)
    
    # Remove special characters but keep Spanish letters
    text = re.sub(r'[^a-zA-Z0-9áéíóúÁÉÍÓÚñÑ\s\.,;:!?()-]', ' ', text)
    
    # Normalize whitespace
    text = re.sub(r'\s+', ' ', text).strip()
    
    return text


def extract_summary(text: str, max_length: int = 200) -> str:
    """Extrae un resumen del texto limitando la longitud."""
    if not text:
        return ""
    
    clean = clean_text(text)
    if len(clean) <= max_length:
        return clean
    
    # Try to cut at sentence boundary
    truncated = clean[:max_length]
    last_period = truncated.rfind('.')
    if last_period > max_length * 0.5:
        return truncated[:last_period + 1]
    
    return truncated + "..."
