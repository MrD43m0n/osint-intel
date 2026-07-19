# Arquitectura del Motor OSINT Intel - COP

## Stack
- **Backend**: FastAPI + SQLAlchemy + PostgreSQL (con PostGIS planificado)
- **Frontend**: React 19 + TypeScript 5.4 + Leaflet + Recharts
- **Mensajería**: Kafka + WebSocket (tiempo real)
- **IA/NLP**: spaCy (es_core_news_sm) + pipeline propio para NER Perú

## Componentes

### 1. Risk Engine
- `risk_engine/signals.py` - 21 señales de riesgo:
  - Amenaza: type, geo_risk, sentiment, escalation_probability
  - Vulnerabilidad: critical_infrastructure, route_disruption, population_exposure
  - Exposición: population_exposure, resource_distance, operational_impact
  - Velocidad: velocity, spike, escalation_probability
  - Confianza: confidence_score, source_rep, misinformation_risk
- `risk_engine/aggregator.py` - Pesos dinámicos por tipo de incidente
- `risk_engine/engine.py` - Motor con alertas descriptivas en texto

### 2. Correlation Engine
- `correlation_engine.py` - Correlación multidimensional:
  - Semántica (embeddings, 0.35)
  - Temporal (0.15)
  - Espacial (0.20)
  - Entidades (0.10)
  - Narrativa (0.10)
  - Fuente (0.10)
  - Umbral de agrupación: > 0.45
  - Detección de duplicados (> 0.85) y campañas coordinadas
  - Clustering (componentes conectados)
  - Generación automática de `CopIncident` desde clusters

### 3. SITREP Service
- `sitrep_service.py` - Generación automática de informes de situación
  - JSON estructurado con resumen, distribución de riesgo, top eventos
  - Exportación a texto plano
  - Almacenado en `cop_sitrep_reports`

### 4. NLP Service
- `nlp_service.py` - Pipeline NLP completo:
  - NER para Perú (distritos, carreteras, instituciones, infraestructura crítica)
  - Extracción de impacto (fallecidos, heridos, daños materiales)
  - Detección de rumores y desinformación
  - Resumen automático (sentencias relevantes)
  - Ranking operacional (critico/alto/medio/rutina)
  - Extracción de keywords
  - Análisis de sentimiento por entidad

### 5. Geo Service
- `geo_service.py` - Geocodificación:
  - Diccionario de distritos del Perú (100+)
  - Carreteras principales y puntos kilométricos
  - Bases militares e instituciones gubernamentales
  - Extracción de coordenadas desde texto
  - Estimación de coordenadas en rutas (km)

## Nuevas Tablas en PostgreSQL
- `sources` - Fuentes de información con reputación
- `source_reliability` - Trazabilidad de confiabilidad por fuente
- `watchlists` - Listas de seguimiento por entidad
- `alert_rules` - Reglas de alerta configurables
- `operator_actions` - Bitácora de acciones del operador
- `cop_sitrep_reports` - Reportes de situación generados

## Endpoints
- `GET/POST /sitrep/reports` - CRUD de SITREP
- `GET /sitrep/reports/{id}/text` - Texto plano del SITREP
- `GET/POST /sitrep/sources` - Gestión de fuentes
- `GET/POST /sitrep/reliability` - Confiabilidad de fuentes
- `GET/POST/DELETE /sitrep/watchlists` - Listas de seguimiento
- `GET/POST /sitrep/alert-rules` + `PATCH toggle` - Reglas de alerta
- `GET/POST /sitrep/actions` - Bitácora de operador

## Próximos Pasos
1. PostGIS para consultas espaciales nativas
2. Celery/Dramatiq para tareas asíncronas pesadas
3. Elasticsearch para búsqueda full-text
4. Grafana + Prometheus para monitoreo
5. Exportación SITREP a PDF (Jinja2 + WeasyPrint)
6. Geocercas activas con alertas automáticas
