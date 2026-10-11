# AUDITORÍA DE LIMITACIONES Y DEFICIENCIAS — OSINT Intel

| Campo | Valor |
|-------|-------|
| **Proyecto** | OSINT Intel — Plataforma OSINT para Perú |
| **Repositorio** | `/home/mr-daemon/osint-intel` (`main` @ `61bafcc`) |
| **Fecha** | 09 de octubre de 2026 |
| **Documento complementario** | `INFORME_TECNICO_EXHAUSTIVO.md` |
| **Objetivo** | Determinar, con evidencia, qué **no** puede hacer el sistema y qué hace mal |
| **Veredicto** | **NO APTO PARA PRODUCCIÓN** (protoripo avanzado / demostrador) |

> Criterios de estado usados: **VERIFICADA FUNCIONAL · IMPLEMENTADA NO PROBADA · PARCIAL · SIMULADA/MOCK · ROTA · NO IMPLEMENTADA · NO VERIFICADA**.
> Severidades: **CRITICAL · HIGH · MEDIUM · LOW · INFO**.
> Prioridades: **P0** (bloqueante) · **P1** (grave) · **P2** (mejora) · **P3** (deseable).
> Sin secretos: cuando un hallazgo se refiere a credenciales, se cita el archivo y la línea, **nunca el valor**.

---

## 6.1 Dictamen ejecutivo

OSINT Intel no está listo para producción ni para uso operativo real. Es un **demostrador amplio** que cubre muchas pantallas y endpoints, pero cuyas capacidades centrales de inteligencia están rotas, simuladas o desconectadas:

1. **El pipeline automático de inteligencia no funciona.** Los consumidores Kafka `nlp_consumer` y `risk_consumer` lanzan excepciones en cada mensaje (contrato NLP roto y asignación `dict`→`Float`). La cadena fuente→evento→riesgo→alerta no se completa. Además, la ingesta está desactivada (`INGESTION_ENABLED=false`).
2. **No hay IA generativa.** El "RAG" devuelve plantillas; no existe llamada a ningún LLM. La recuperación semántica pgvector no funciona y `/ai/query` responde HTTP 500.
3. **Las fuentes externas no alimentan la inteligencia.** Seis fuentes reales escriben en `external_events`, tabla que ningún módulo central lee. Sin acción manual, no generan eventos, riesgos, alertas ni incidentes.
4. **Seguridad insuficiente.** Módulo SITREP completo y endpoint de seed son anónimos; `/files` presenta IDOR; `/uploads` se sirve sin autenticación; la autorización por rol es casi inexistente fuera de `/users` y `/audit`.
5. **Despliegue y pruebas frágiles.** No hay compose de producción, las migraciones no se aplican, el CI falla (lint frontend roto, `env_file` inexistente) y la suite de pruebas no es ejecutable en el entorno auditado.

La base aprovechable es el **COP** (incidentes, recursos, tareas, timeline, snapshots, recomendaciones), la **capa de fuente→`external_events`**, el **proxy de tiles** y la **custodia de datos con borrado lógico** (en código). Todo lo demás requiere corrección sustancial antes de considerarse utilizable.

---

## 6.2 Matriz de capacidades

| ID | Módulo | Capacidad esperada | Estado verificado | Evidencia | Limitación principal |
|---|---|---|---|---|---|
| CAP-01 | Ingesta Kafka | Ingesta automática E2E | ROTA | `streaming/nlp_consumer.py:32,36`; `streaming/risk_consumer.py:39-42` | Excepciones por mensaje; ingesta desactivada |
| CAP-02 | RAG/LLM | Respuestas generadas por IA | SIMULADA/MOCK + ROTA | `rag_service.py:266,281,76-79` | Sin LLM; recuperación pgvector falla; endpoint 500 |
| CAP-03 | Embeddings | Búsqueda semántica vectorial | PARCIAL | `embedding_service.py`; BD `events.embedding` | Solo título; pgvector ausente; coseno in-memory |
| CAP-04 | NLP | NER/idioma/sentimiento con modelo | NO IMPLEMENTADA | spaCy instalado, 0 imports en `app/` | Regex/diccionarios; contrato de consumidor roto |
| CAP-05 | Riesgo | Motor de riesgo | IMPLEMENTADA NO PROBADA | `risk_engine/engine.py:33-71` | Heurística determinista; señales sin ponderar |
| CAP-06 | Correlación | Grupos/campañas | IMPLEMENTADA NO PROBADA | `correlation/engine.py`; `correlation_engine_v2.py` | Ponderada aditiva; campañas solo por seeds |
| CAP-07 | Fuentes OSINT | Integración al pipeline | PARCIAL | `external_event_service.upsert_event` | Aisladas en `external_events`, write-only |
| CAP-08 | COP incidentes | Ciclo de vida | VERIFICADA (código) | `cop_service.py` | Seeds/datos demo; sin migraciones aplicadas |
| CAP-09 | COP geocercas | Alertas enter/exit | NO IMPLEMENTADA | 0 `point_in_polygon`/`check_geofence` | Solo visuales |
| CAP-10 | SITREP contenido | Informe derivado de datos | VERIFICADA (código) | `sitrep_enhanced.py` | Depende de datos; vacío sin ellos |
| CAP-11 | SITREP PDF | Export PDF | ROTA | `routes/sitrep.py:50-62` | Devuelve `text/plain` `.txt` |
| CAP-12 | Geolocalización | Coordenadas fiables | PARCIAL | `utils/coords.py`; `nlp_service._estimate_km_coordinates` | Centroides + interpolación; falsa precisión |
| CAP-13 | Alertas | Alertas por umbral | PARCIAL | `risk_engine/engine.py` | Sin umbral; duplicadas |
| CAP-14 | WebSocket | Notificaciones por rol | PARCIAL | `main.py` WS; `ws_auth.py` | Canal broadcast compartido |
| CAP-15 | Seguridad | AuthZ granular | NO IMPLEMENTADA | `routes/sitrep.py`, `/files`, `/uploads` | Superficie anónima/IDOR |
| CAP-16 | Migraciones | Esquema gestionado | ROTA | `migrations/versions/71175197a3d9*`; `main.py` `create_all` | Tres autoridades; cadena no aplica |
| CAP-17 | Caché | Anti-estampida | PARCIAL | `core/redis_cache.py` vs `core/cached.py` | Decorador `@cached` sin lock |
| CAP-18 | Pruebas | Cobertura verificada | NO VERIFICADA | 193 `test_`, 0 frontend | `pytest` no instalado; CI roto |
| CAP-19 | CI/CD | Pipeline verde | ROTA | `.github/workflows/ci.yml` | Lint FE falla; `env_file` ausente |
| CAP-20 | Observabilidad | Métricas/alertas | NO IMPLEMENTADA | `core/metrics.py` (en memoria) | Sin Prometheus/Grafana |

---

## 6.3 Lo que el sistema NO puede hacer (hoy)

1. **Procesar automáticamente una fuente en inteligencia.** No hay ruta observable fuente→evento→riesgo→alerta→incidente sin intervención manual.
2. **Responder preguntas con IA.** `/ai/query` no genera lenguaje y, de hecho, falla con HTTP 500.
3. **Buscar semánticamente a escala.** No hay índice vectorial ni operador `<=>`; solo coseno en memoria sobre el lote reciente.
4. **Detectar entidades con un modelo NER.** No usa spaCy ni ningún NER; solo listas y expresiones regulares.
5. **Disparar alertas por entrada/salida de geocerca.** Las geocercas no se evalúan contra posiciones.
6. **Exportar PDF.** El "PDF" es texto plano con extensión `.txt`.
7. **Garantizar el ciclo de vida del esquema.** Alembic no se invoca; una BD limpia se crea por `create_all` con posibles divergencias (`migrate.py`).
8. **Proteger los datos por rol de forma consistente.** Cualquier token (incluso `viewer`) puede borrar incidentes/recursos/tareas y entrenar modelos; SITREP y seed son anónimos.
9. **Correr su propio CI.** El pipeline falla de origen.
10. **Operar sin datos demo.** Sin ingestas ni seeds, el COP y el SITREP aparecen vacíos.

---

## 6.4 Capacidades parciales (funcionan a medias)

| Capacidad | Qué funciona | Qué falta |
|---|---|---|
| Embeddings + deduplicación | Modelo real; coseno; merge de duplicados en lote reciente | Solo título; sin índice; memoria limitada (500 filas) |
| Correlación | Suma ponderada, grupos, endpoints `/c2/correlation/*` | Campañas no conectadas; scores débiles; sin validación |
| WebSocket | Handshake autenticado; reconexión FE | Canal compartido; sin filtrado por incidente/rol |
| Caché | `cached_json` con lock; TTL por clave | `@cached` sin lock; sin TTL en algunas claves |
| Fuentes externas | Fetch real; persistencia y fallback local | No integradas al pipeline; calidad de datos |
| SITREP | Contenido derivado de datos reales | Export no es PDF; auth parcial |
| COP CRUD | Ciclo de vida, soft delete, snapshots | Migraciones no aplicadas; datos demo |

---

## 6.5 Funcionalidades simuladas o mock

| ID | Simulación | Evidencia |
|---|---|---|
| M-01 | Generación de respuesta RAG por plantilla (no LLM) | `rag_service.py:266-303` (docstring: "without external LLM") |
| M-02 | ConfigPage: "Probar Conexión" y "Reiniciar Pipeline" sin handlers | `components/pages/ConfigPage.tsx` (sin `onClick`) |
| M-03 | Detección de campañas solo poblada por seeds | API `/c2/campaigns` lee `CampaignDetectionResult` creado en seed |
| M-04 | `datacrim.service.ts:getStats()` contra `/datacrim/stats` inexistente | `services/datacrim.service.ts:4` |
| M-05 | Riesgo V2 con señales de conteo global (idénticas para todo incidente) | `risk_engine_v2.py` (5/10 señales sin filtro geográfico) |
| M-06 | `_duplicate_probability` en V2 calcula hash y lo descarta | `risk_engine_v2.py` |
| M-07 | `add_100_events.py` inserta vectores aleatorios | script de datos |
| M-08 | Dataset `activos_criticos_lima.tsv`: 147 registros "base militar" (mayoría educativa) | `backend/data/activos_criticos_lima.tsv` |

---

## 6.6 Implementaciones incorrectas (defectos)

> Formato: ID · severidad · módulo · archivo:líneas · esperado · observado · causa · consecuencia · recomendación · esfuerzo.

### DEF-01 · CRITICAL · Kafka/NLP · contrato roto del consumidor
- **Archivo:** `backend/app/services/streaming/nlp_consumer.py:32,36`
- **Esperado:** leer las claves reales de `analyze()` y publicar en `nlp-results`.
- **Observado:** accede a `nlp_result["language"]` / `nlp_result["event_type"]`, claves inexistentes → `KeyError`.
- **Causa raíz:** desalineación entre el retorno de `nlp_service.analyze` y el consumidor.
- **Consecuencia:** cada mensaje muere; `nlp-results` nunca se produce; la cadena se detiene.
- **Recomendación:** alinear contrato con un esquema común y validar con modelos Pydantic; DLQ.
- **Esfuerzo:** 0,5–1 día.

### DEF-02 · CRITICAL · Kafka/riesgo · `dict` asignado a columna `Float`
- **Archivo:** `backend/app/services/streaming/risk_consumer.py:39-42`
- **Esperado:** extraer `result["score"]` (float) antes de persistir y clasificar.
- **Observado:** `score = calculate_risk(...)` (dict) se asigna a `Event.risk_score` (Float) y se pasa a `classify_risk(score)` → `TypeError`.
- **Causa raíz:** `calculate_risk` devuelve un dict con `score_v1`/`score_operational`/`score`.
- **Consecuencia:** el consumidor falla; riesgo no persistido por esta vía.
- **Recomendación:** normalizar el retorno del motor y tipar la interfaz.
- **Esfuerzo:** 0,5 día.

### DEF-03 · CRITICAL · RAG · recuperación pgvector rota y endpoint 500
- **Archivo:** `backend/app/services/rag_service.py:76-79,103-105`
- **Esperado:** búsqueda vectorial válida y fallback funcional.
- **Observado:** SQL `embedding::vector <=> :embedding::vector` sobre columna `Text`, extensión `vector` ausente; el `except` llama al fallback sin `rollback()` → `InFailedSqlTransaction`; `/ai/query` → HTTP 500.
- **Causa raíz:** pgvector nunca implementado; manejo de transacción incorrecto.
- **Consecuencia:** el endpoint estrella de "IA" no responde.
- **Recomendación:** implementar pgvector de raíz o eliminar el RAG; añadir rollback.
- **Esfuerzo:** 3–5 días (pgvector) o 0,5 día (retirar).

### DEF-04 · HIGH · Seguridad · IDOR y listado global en `/files`
- **Archivo:** `backend/app/routes/files.py:40,52-77`; `services/file_service.py:110-128`
- **Esperado:** filtrar por `uploaded_by_id` (o rol admin) en listar/descargar/borrar.
- **Observado:** opera por id sin verificar propiedad; `GET /files` lista todos.
- **Consecuencia:** fuga y destrucción de documentos de otros usuarios.
- **Recomendación:** filtro por propietario + rol; usar `Path.resolve` para evitar traversal.
- **Esfuerzo:** 0,5–1 día.

### DEF-05 · HIGH · Seguridad · `/uploads` sin autenticación
- **Archivo:** `backend/app/main.py:206`
- **Esperado:** servir archivos por endpoint autenticado y con control de propiedad.
- **Observado:** `StaticFiles` montado directamente sobre `upload/`.
- **Consecuencia:** cualquiera con la URL descarga archivos.
- **Recomendación:** servir vía `routes/files.py` con auth.
- **Esfuerzo:** 0,5 día.

### DEF-06 · HIGH · Seguridad · módulo SITREP y seed anónimos
- **Archivo:** `backend/app/routes/sitrep.py` (router sin dependencia); `routes/c2_enhanced.py` (`/c2/seed-risk-demo`)
- **Esperado:** exigir JWT y rol adecuado en todas las rutas de escritura.
- **Observado:** `POST /c2/seed-risk-demo` escribe datos demo sin auth; el CRUD SITREP completo es anónimo.
- **Consecuencia:** inyección/borrado anónimo de datos operativos.
- **Recomendación:** `dependencies=[Depends(get_current_user)]` + rol en mutaciones.
- **Esfuerzo:** 0,5–1 día.

### DEF-07 · HIGH · Seguridad · autorización gruesa (cualquier rol destruye)
- **Archivo:** `routes/cop.py`, `routes/c2_enhanced.py`, `routes/raw_items.py` (`/ml/train`)
- **Esperado:** `admin`/`analyst` para mutaciones destructivas y entrenamiento.
- **Observado:** la jerarquía `require_role` solo se aplica a `/users`, `/audit`, `/admin`.
- **Consecuencia:** un `viewer` puede eliminar incidentes/recursos/tareas y entrenar modelos.
- **Recomendación:** aplicar `require_role` por método/efecto.
- **Esfuerzo:** 1–2 días.

### DEF-08 · HIGH · Seguridad · JWT refresh no validado por tipo
- **Archivo:** `app/core/auth.py` (`get_current_user`)
- **Esperado:** verificar `payload["type"] == "access"`; refresh solo en `/auth/refresh`.
- **Observado:** no se valida `type`; un refresh (168 h) sirve como access.
- **Consecuencia:** ventana de sesión ampliada indebidamente.
- **Recomendación:** validar `type`; rotación/blacklist de refresh.
- **Esfuerzo:** 0,5 día.

### DEF-09 · HIGH · Datos/Geo · falsa precisión y dataset erróneo
- **Archivo:** `utils/coords.py`; `nlp_service._estimate_km_coordinates`; `data/activos_criticos_lima.tsv`
- **Esperado:** coordenadas con incertidumbre declarada; datos correctamente tipificados.
- **Observado:** centroides e interpolación km con 4–8 decimales; 147 registros "base militar" (mayoría educativa).
- **Consecuencia:** decisiones tácticas sobre ubicaciones falsas.
- **Recomendación:** campo de precisión/confianza, geocoding real, corregir el dataset.
- **Esfuerzo:** 2–3 días.

### DEF-10 · HIGH · Migraciones · esquema no gestionado
- **Archivo:** `migrations/versions/71175197a3d9_initial_schema.py`; `main.py` (`create_all`); `backend/migrate.py`
- **Esperado:** Alembic como única autoridad, aplicado en despliegue.
- **Observado:** la migración inicial no crea tablas/columnas; `create_all` crea el esquema; `migrate.py` añade columnas fuera de modelo (drift).
- **Consecuencia:** no hay trazabilidad ni upgrades reproducibles.
- **Recomendación:** regenerar la cadena Alembic desde modelos; eliminar `create_all`/`migrate.py`.
- **Esfuerzo:** 2–4 días.

### DEF-11 · HIGH · Alertas · sin umbral y duplicadas
- **Archivo:** `risk_engine/engine.py` (`generate_alert_if_needed`); `streaming/risk_consumer.py`
- **Esperado:** alerta por umbral, una vez por evento.
- **Observado:** alerta para toda severidad; el cálculo se repite en `process_event` y en `risk_consumer`.
- **Consecuencia:** ruido, alertas duplicadas y broadcasts WS repetidos.
- **Recomendación:** umbral configurable + idempotencia por evento.
- **Esfuerzo:** 1 día.

### DEF-12 · MEDIUM · Kafka · auto-commit y ausencia de DLQ
- **Archivo:** `core/kafka_consumer.py`
- **Esperado:** commit manual tras éxito; DLQ en fallo; `consumer_timeout_ms` mayor.
- **Observado:** `enable_auto_commit=True`; sin DLQ; consumidores recreados cada ~1 s.
- **Consecuencia:** pérdida de mensajes y ciclos de reconexión.
- **Recomendación:** commit manual, DLQ, ajuste de timeout.
- **Esfuerzo:** 1–2 días.

### DEF-13 · MEDIUM · Rate limiting · fail-open y limiter muerto
- **Archivo:** `core/rate_limiter.py`
- **Esperado:** fail-closed (o restrictivo) ante caída de Redis; fallback en memoria operativo.
- **Observado:** error de Redis = permitir todo; `InMemoryRateLimiter` inalcanzable.
- **Consecuencia:** sin límite si Redis cae.
- **Recomendación:** fallback en memoria efectivo y política fail-closed.
- **Esfuerzo:** 0,5 día.

### DEF-14 · MEDIUM · Caché · `@cached` sin lock/TTL
- **Archivo:** `core/cached.py` vs `core/redis_cache.py`
- **Esperado:** usar `cached_json` con lock y TTL.
- **Observado:** decorador sin lock ni timeouts de socket.
- **Consecuencia:** stampede y bloqueos.
- **Recomendación:** unificar en `cached_json`.
- **Esfuerzo:** 0,5 día.

### DEF-15 · MEDIUM · API · `GET /events/{id}` devuelve `null` con 200
- **Archivo:** `routes/events.py:77-80`
- **Esperado:** `404` si no existe.
- **Observado:** retorna `None` → 200 con cuerpo `null`.
- **Consecuencia:** clientes no detectan ausencia.
- **Recomendación:** `HTTPException(404)`.
- **Esfuerzo:** horas.

### DEF-16 · MEDIUM · Frontend · errores silenciados y estados obsoletos
- **Archivo:** `services/layerData.service.ts`, `services/importToCop.ts`, `components/pages/BomberosPage.tsx`, `SutranPage.tsx`, `MilitaresPage.tsx`, `store/useDelitoStore.ts`, `store/useRiskStore.ts`
- **Esperado:** estado de error visible y datos no obsoletos.
- **Observado:** servicios tragan errores (`[]`/`false`); una página borra datos al fallar, otras muestran datos viejos; `error` calculado no renderizado; `components: {}` hardcodeado.
- **Consecuencia:** operador cree que "no hay datos" cuando en realidad falló.
- **Recomendación:** estados de error explícitos + `AbortController`/debounce.
- **Esfuerzo:** 2–3 días.

### DEF-17 · MEDIUM · ConfigPage decorativa
- **Archivo:** `components/pages/ConfigPage.tsx`
- **Esperado:** acciones reales (probar conexión, reiniciar pipeline) y persistencia.
- **Observado:** sin `onClick`; `defaultValue` no persiste; `aria-checked={true}` fijo.
- **Consecuencia:** falsa sensación de configuración.
- **Recomendación:** conectar a API o retirar la pantalla.
- **Esfuerzo:** 1–2 días.

### DEF-18 · LOW · Seguridad · fuga de detalles en errores
- **Archivo:** `routes/health.py`, `routes/c2_enhanced.py`, `routes/cop.py`
- **Observado:** `str(e)` expuesto en `HTTPException`; sin handler global.
- **Recomendación:** handler global que oculte detalles.
- **Esfuerzo:** horas.

### DEF-19 · LOW · Configuración muerta
- **Archivo:** `core/config.py`
- **Observado:** `SPACY_MODEL`, `EMBEDDING_MODEL`, `EMBEDDING_SIMILARITY_THRESHOLD` declarados y nunca leídos.
- **Recomendación:** usar o eliminar.
- **Esfuerzo:** horas.

### DEF-20 · LOW · Ingesta sin resiliencia
- **Archivo:** `core/kafka_producer.py`, `services/ingestion_service.py`
- **Observado:** `flush()` por mensaje; sin idempotencia; ingesta gated por `INGESTION_ENABLED=false` con claves NewsAPI/GNews vacías; sin reintentos/backoff.
- **Recomendación:** batching, idempotencia, reintentos, estado de salud por fuente.
- **Esfuerzo:** 2–3 días.

---

## 6.7 Contradicciones entre la documentación y el sistema real

| ID | Documento | Afirmación | Realidad | Severidad |
|---|---|---|---|---|
| C-01 | `INFORME_TECNICO.md` | "RAG Agent" con recuperación semántica | Plantilla sin LLM; pgvector roto; endpoint 500 | CRITICAL |
| C-02 | `INFORME_TECNICO.md` | "21 señales ponderadas" | 11 en v1, 14 en operativo; 2 sin uso | HIGH |
| C-03 | `INFORME_TECNICO.md` | NLP con spaCy | SpaCy instalado pero jamás importado | HIGH |
| C-04 | `INFORME_TECNICO.md` | Fuentes externas integradas | Solo escriben `external_events`, sin lectores centrales | HIGH |
| C-05 | `INFORME_TECNICO.md` | "Export PDF" SITREP | `text/plain` con `.txt` | HIGH |
| C-06 | `INFORME_TECNICO.md` | Pipeline Kafka de eventos | Consumidores rotos; ingesta desactivada | CRITICAL |
| C-07 | `INFORME_TECNICO.md` | "Soft delete + CRUD v1.2" | Código sí, migraciones no aplicadas | MEDIUM |
| C-08 | `INFORME_TECNICO.md` | Caché anti-estampida | `cached_json` sí; `@cached` no | LOW |
| C-09 | `README`/docs | "IA/NLP avanzado" | Regex/diccionarios | HIGH |
| C-10 | `INFORME_TECNICO.md` | Basemaps/proxy tiles | Correcto (única sección plenamente acertada) | INFO |

---

## 6.8 Debilidades de seguridad (consolidado)

| ID | Hallazgo | Severidad | Referencia |
|---|---|---|---|
| SEC-01 | IDOR + listado global en `/files` | HIGH | `routes/files.py:40,52-77` |
| SEC-02 | `/uploads` servido sin auth | HIGH | `main.py:206` |
| SEC-03 | SITREP completo anónimo | HIGH | `routes/sitrep.py` |
| SEC-04 | `POST /c2/seed-risk-demo` anónimo (escritura) | HIGH | `routes/c2_enhanced.py` |
| SEC-05 | Autorización por rol casi inexistente; `viewer` destruye y entrena | HIGH | `routes/cop.py`, `raw_items.py` |
| SEC-06 | JWT refresh válido como access (`type` no validado) | MEDIUM | `core/auth.py` |
| SEC-07 | API key con rol admin si se configura (superficie latente) | MEDIUM | `core/auth.py` |
| SEC-08 | CORS `*` + credenciales en dev | MEDIUM | `.env:6`; `core/config.py` |
| SEC-09 | Errores exponen `str(e)` | LOW | varios routers |
| SEC-10 | `run.sh` genera `.env` con CORS `*` y credenciales admin por defecto | MEDIUM | `run.sh` |
| SEC-11 | WebSocket: canal broadcast compartido, sin filtrado por rol/incidente | LOW | `main.py`, `ws_auth.py` |
| SEC-12 | Rate limiting fail-open | MEDIUM | `core/rate_limiter.py` |

**Principios:** el sistema **sí** cumple con: hash bcrypt, JWT firmado, `.env` fuera de git, registro forzado a `viewer`, `validate_production()` en producción.

---

## 6.9 Limitaciones de la ingesta OSINT

- **Desconexión de las dos mitades:** fuentes externas → `external_events` (write-only); pipeline central → Kafka (desactivado). Nada une ambas.
- **Datos en vivo sin persistencia:** `/datacrim/*` consulta ArcGIS en cada request (latencia y dependencia externa; sin caché).
- **Dependencia de scraping:** la ingesta central (12 RSS + RPP + scrapers + fork de Google News) puede romperse por cambios de HTML; sin validación de esquema ni alertas de fuente caída.
- **Sin control de deduplicación entre fuentes:** `content_hash` existe para `external_events`, pero no hay dedupe cross-source hacia `events`.
- **Sin trazabilidad de procedencia hacia el COP:** la importación manual no preserva la fuente original en el incidente.
- **Cobertura limitada al Perú urbano**; gazéter y activos sesgados a Lima.

---

## 6.10 Límites de la IA

- **No hay LLM** en ningún punto (búsqueda de `openai`/`anthropic`/`llama` = 0).
- **RAG = plantilla**; el endpoint falla.
- **Embeddings monolingües** (`all-MiniLM-L6-v2`, inglés) para contenido español; se embebe solo el título.
- **Sin NER real**; entidades por diccionario.
- **Clasificación sin artefacto preentrenado**; el modelo sklearn solo existe si se entrena en caliente.
- **"Predicción"/"probabilidad"** son umbrales aditivos, no probabilidades calibradas.
- **Sin evaluación de calidad** (métricas tipo F1, precisión/recall) ni conjunto de validación.

---

## 6.11 Precisión geográfica

- Gazéter de centroides con coordenadas compartidas entre regiones/capitales.
- Interpolación lineal de "km" sobre carreteras (falsa precisión en autopistas y áreas rurales).
- Dataset con precisiones sub-métricas y coordenadas duplicadas entre instalaciones.
- **Sin geocoding** de direcciones ni validación contra cartografía oficial.
- **Sin representación de incertidumbre** (campo `estimated` existe en un helper pero no se propaga como radio de confianza).

---

## 6.12 Fallos de integración

| ID | Integración | Fallo |
|---|---|---|
| INT-01 | Kafka NLP | `KeyError` por contrato |
| INT-02 | Kafka riesgo | `TypeError` dict→Float |
| INT-03 | pgvector | Extensión/columna/index ausentes |
| INT-04 | spaCy | Instalado, no integrado |
| INT-05 | Frontend↔SITREP PDF | Consumidor espera PDF, recibe `.txt` |
| INT-06 | Frontend↔DataCrim stats | `/datacrim/stats` inexistente |
| INT-07 | Frontend↔RAG | Sin UI para `/ai/*` |
| INT-08 | Ingesta↔`INGESTION_ENABLED` | Desactivada por configuración |
| INT-09 | Fuentes↔pipeline | Sin puente automático |
| INT-10 | CI `integration-test` | `env_file` ausente rompe `docker compose` |
| INT-11 | Migraciones↔modelos | Drift de columnas (`migrate.py`) |

---

## 6.13 Deuda técnica

1. **Doble/ triple implementación** de motores (riesgo, correlación), con variantes muertas usadas solo por tests.
2. **Configuración muerta** y parámetros no usados.
3. **Manejo de errores inconsistente** (traga/o expone).
4. **Sin lockfile** en backend ni frontend (cotas `>=`), builds no reproducibles.
5. **Sin cobertura de pruebas frontend** y backend no ejecutable.
6. **Sin observabilidad real** (métricas en memoria).
7. **Scripts de datos peligrosos** (`add_100_events.py` con vectores aleatorios).
8. **Seeds** como sustituto de datos reales en demo.
9. **Ausencia de documentación de contrato de datos** entre capas.
10. **Tres mecanismos de esquema** en paralelo.

---

## 6.14 Comparación con auditorías previas

Fuente: `QA_AUDIT_REPORT.md` (13/08/2026; 44 hallazgos: 0 CRITICAL, 9 HIGH, 20 MEDIUM, 11 LOW, 4 INFO) y `docs/audit/` (22 informes).

| Tema de auditoría previa | Estado actual observado |
|---|---|
| 9 hallazgos HIGH | Persisten en su mayoría (seguridad, pipeline, migraciones) |
| `20_PENDING_WORK.md` (16 ítems) | Sin evidencia de cierre; varios siguen abiertos |
| Promesa de pgvector/RAG | No implementado (se convirtió en simulación) |
| Promesa de spaCy | No implementado |
| Pruebas/CI | Siguen fallando |
| Soft delete v1.2 | En código; no aplicable por migraciones |

**Conclusión de la comparación:** la documentación de mejoras se ha ido acumulando (`INFORME_TECNICO.md` v1.2.0) mientras las correcciones de fondo **no se materializaron**; se ha documentado más de lo que se ha reparado.

---

## 6.15 Priorización (P0–P3)

| Prioridad | Hallazgos |
|---|---|
| **P0 — Bloqueantes** | DEF-01, DEF-02, DEF-03, DEF-06, SEC-01, SEC-02, DEF-10 |
| **P1 — Graves** | DEF-04, DEF-05, DEF-07, DEF-08, DEF-09, DEF-11, INT-06, INT-07, CAP-10/11 (PDF) |
| **P2 — Mejoras** | DEF-12, DEF-13, DEF-14, DEF-15, DEF-16, DEF-17, SEC-08, SEC-10, CAP-06, CAP-10/11 |
| **P3 — Deseables** | DEF-18, DEF-19, DEF-20, SEC-11, observabilidad, i18n embeddings, lockfiles |

---

## 6.16 Plan de remediación recomendado

**Fase 0 — Contención (1–2 días):** cerrar endpoints anónimos (SITREP, seed), montar `/uploads` tras auth, aplicar control de propiedad en `/files`, añadir `require_role` en mutaciones, validar `type` de JWT.

**Fase 1 — Reparar el núcleo (1–2 semanas):** corregir contrato NLP (`nlp_consumer`) y tipado de riesgo (`risk_consumer`); unificar el motor de riesgo en una sola API (float); decidir pgvector (implementarlo o retirar el RAG y corregir el 500); implementar PDF real o renombrar el endpoint a texto.

**Fase 2 — Integración (1–2 semanas):** puente `external_events`→`events` (o unificar ingesta); conectores de campañas/correlación a la API; alertas por umbral idempotentes; DLQ y commit manual en Kafka.

**Fase 3 — Esquema y despliegue (1 semana):** regenerar Alembic desde modelos; eliminar `create_all`/`migrate.py`; crear `docker-compose.prod.yml` sin bind mounts, con políticas de reinicio, secretos y healthchecks; arreglar CI (lint FE, `env_file`).

**Fase 4 — Calidad (continuo):** habilitar y hacer verde la suite de pruebas; añadir tests de frontend y E2E; observabilidad (Prometheus/Grafana); lockfiles; validación de calidad de IA/geo.

**Fase 5 — IA real (opcional, 3–6 semanas):** embeddings multilingües, NER real, índice vectorial, evaluación con métricas; integración de un LLM real solo tras cerrar lo anterior.

---

## 6.17 Condiciones mínimas para considerar producción

1. Todos los P0 resueltos y verificados con pruebas automatizadas en verde.
2. Autenticación y autorización por rol en el 100% de endpoints de escritura; sin IDOR; `/uploads` protegido.
3. Pipeline de eventos funcionando E2E con tolerancia a fallos (DLQ, commit manual, idempotencia).
4. Esquema gestionado por Alembic con despliegue reproducible.
5. Manejo de errores sin fuga de detalles y con `rollback` correcto.
6. `docker-compose.prod.yml` con secretos, reinicios, límites y sin código montado.
7. CI en verde (lint, tests, build) y CD con rollback.
8. Observabilidad básica y alertas operativas.
9. Evaluación de calidad de datos/geo/IA con métricas y radios de incertidumbre.
10. Eliminación o reetiquetado honesto de las capacidades no implementadas (RAG/LLM, spaCy, geocercas activas, PDF).

---

## 6.18 Conclusión crítica — 10 preguntas de cierre

1. **¿El sistema procesa automáticamente inteligencia de fuentes abiertas?**
   No. El pipeline Kafka está roto y desactivado; las fuentes quedan aisladas.
2. **¿El "RAG" genera respuestas con IA?**
   No. Son plantillas; no hay LLM; el endpoint devuelve HTTP 500.
3. **¿La búsqueda semántica funciona a escala?**
   No. No hay pgvector; solo coseno en memoria sobre títulos recientes.
4. **¿El NLP usa modelos (spaCy/NER)?**
   No. Regex y diccionarios; spaCy instalado pero nunca importado.
5. **¿El motor de riesgo es predictivo y calibrado?**
   No. Es una suma heurística determinista; "probabilidad" es un umbral.
6. **¿La correlación detecta campañas reales?**
   No. La detección de campañas no está conectada a la API y no modela actores.
7. **¿Las geocercas disparan alertas?**
   No. Son solo visuales; no hay evaluación punto-en-polígono.
8. **¿El export de SITREP es PDF?**
   No. Es texto plano con extensión `.txt`.
9. **¿El sistema es seguro de desplegar?**
   No. Endpoints anónimos, IDOR, `/uploads` abierto y autorización por rol casi inexistente.
10. **¿Sobreviviría un despliegue real?**
    No. Sin migraciones aplicadas, sin compose de producción, sin observabilidad y con CI roto.

**Veredicto final:** OSINT Intel es un **protoripo demostrativo con valor de COP y capa de fuentes**, pero sus capacidades de inteligencia anunciadas no están operativas. Continuar construyendo nuevas funcionalidades antes de cerrar los P0 aumentaría la deuda y la brecha entre documentación y realidad.

---

*Documento complementario de `INFORME_TECNICO_EXHAUSTIVO.md`. Todas las referencias de archivo corresponden al estado del repositorio en el commit auditado.*
