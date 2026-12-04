---
name: agregar-fuente-osint
description: Usar cuando se pida integrar una nueva fuente de datos OSINT a osint-intel (un scraper, una API pública peruana, un feed de eventos geolocalizados). Automatiza el scaffold siguiendo el patrón ya usado por datacrim, bomberos, sutran, sismos, cnat y militares.
---

# Agregar una fuente OSINT nueva

## Cuándo usar esta skill
El usuario pide agregar una fuente de datos pública nueva (ej. "agrega una fuente de alertas de tránsito de la PNP", "integra el feed de X institución").

## Pasos

1. **Elegir la plantilla más parecida.** Compara la fuente nueva contra las existentes en `backend/app/services/` y `backend/app/routes/`:
   - API JSON/REST con coordenadas → usar `datacrim_service.py` (ArcGIS REST) o `sutran_service.py` (API GIS) como plantilla.
   - Scraping HTML → usar `bomberos_service.py` o `scrapers.py` (rotación de user-agents, `tenacity` retries).
   - RSS/feed → usar `noticias_service.py` o `militares_service.py`.
   Lee el archivo elegido completo antes de copiar el patrón.

2. **Crear `backend/app/services/<fuente>_service.py`**: cliente de la fuente + normalización a los campos comunes (coordenadas vía `utils/coords.py`, limpieza de texto vía `utils/text_cleaner.py`, hash de contenido vía `utils/content_hash.py` para deduplicar).

3. **Crear `backend/app/routes/<fuente>.py`**: router FastAPI con los endpoints mínimos (listar, por id si aplica). Registrarlo en `backend/app/main.py` en el mismo bloque donde están los demás routers de fuentes (`datacrim`, `bomberos`, `sutran`, `sismos`, `cnat`, `noticias`, `militares`).

4. **Modelo de datos**: si la fuente cabe en `models/event.py` o `models/external_event.py`, reutilízalos (no crear modelo nuevo). Si necesita campos propios, crear el modelo en `backend/app/models/` y su migración con `alembic revision --autogenerate -m "add <fuente> table"` (revisar el archivo generado en `backend/migrations/versions/` antes de aplicarlo).

5. **Scheduler**: si la fuente debe refrescarse periódicamente, registrarla en `backend/app/services/ingestion_service.py` siguiendo el patrón APScheduler ya usado ahí.

6. **Tests**: crear `backend/tests/test_<fuente>.py` con al menos: un test de normalización/parseo de un payload de ejemplo, y un test de la ruta (usando las fixtures de `backend/tests/conftest.py`).

7. **Verificar**: `cd backend && pytest tests/test_<fuente>.py -v && ruff check . && mypy app --ignore-missing-imports --no-strict-optional`.

8. Si la fuente es relevante para el frontend, coordinar con el subagente `frontend-cop-specialist` para exponerla como página/capa nueva (no asumir que se necesita UI nueva sin confirmarlo con el usuario).

## No hacer
- No reinventar el cliente HTTP: usar `httpx`/`requests` con `tenacity` igual que las fuentes existentes.
- No omitir el hash de contenido — es el mecanismo de deduplicación de todo el pipeline.
