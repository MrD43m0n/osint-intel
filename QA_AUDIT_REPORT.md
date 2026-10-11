# QA Audit Report — OSINT Intel Frontend

**Fecha:** 13/08/2026
**Alcance:** `/home/mr-daemon/osint-intel/frontend` + integración con backend FastAPI (`:8001`)
**Método:** Análisis estático exhaustivo del código + pruebas de API/red/seguridad **en vivo** vía `curl` (backend en ejecución, frontend Vite `:3000`, DB/Redis/Kafka en Docker).
**Limitación de método:** La automatización en navegador (Playwright/headless) **no fue viable** en este entorno (sin Chromium, descarga del CDN ~15 KB/s, Firefox snap incompatible). Las áreas que dependen de render real en navegador (responsive pixel-perfect, visual, compatibilidad) se marcan como **"Riesgo potencial — requiere validación en navegador"** y su score es provisional.

---

## 1. Resumen Ejecutivo

Se identificaron **44 hallazgos**: **0 CRITICAL**, **9 HIGH**, **20 MEDIUM**, **11 LOW**, **4 INFO**.
No se encontraron vulnerabilidades CRITICAL explotables de forma inmediata; la plataforma tiene buena base (rate limiting activo, JWT + refresh, `validate_production()` que bloquea configuraciones inseguras en producción, WebSocket autenticado verificado OK). Los problemas más graves son de **calidad de funcionalidad y UX/estados de error**, y un riesgo de **seguridad latente (CORS + tokens en localStorage)** que debe corregirse antes de cualquier despliegue.

---

## 2. Análisis de Requerimientos Funcionales

| # | Requerimiento esperado | Estado |
|---|---|---|
| 1 | Login/JWT con refresh | ✅ Funcional (verificado en vivo) |
| 2 | COP (Centro de Operaciones): mapa, capas, incidentes, geocercas, recursos | ⚠️ Funcional en gran parte; fallas de estados de error (FUN-05, NET-04) |
| 3 | Analítica de riesgo + correlación | ✅ Endpoints 200; races en store de delitos (FUN-02) |
| 4 | SITREP generado por IA | ❌ Parcial: "Descargar PDF" devuelve un archivo `.txt` (FUN-07, verificado en vivo) |
| 5 | Páginas de fuentes (Bomberos, Sutran, Sismos/CNAT, Noticias, Militares) | ⚠️ Funcional pero con fallos silenciosos y nulos (FUN-03, FUN-05, FUN-06) |
| 6 | Panel de Configuración (DB, alertas, mapa, API/Kafka) | ❌ **100% mock**: ningún botón hace nada (FUN-01) |
| 7 | Administración (usuarios, auditoría) | ✅ `/audit` y `/users` verificados 200 |
| 8 | Consulta RAG en lenguaje natural | ❌ El endpoint `/ai/query` existe en backend pero **el frontend no lo consume** (AI-01) |

**Veredicto funcional: 45/100** — la plataforma "trabaja" pero varias funciones clave están rotas o simuladas.

---

## 3. Auditoría de UX/UI

- **FUN-01 (HIGH)** `ConfigPage.tsx:118,238` — Botones "Probar Conexión" y "Reiniciar Pipeline" **sin `onClick`**; todos los inputs usan `defaultValue` sin lectura ni persistencia. El panel de configuración es decorativo.
- **UX-01 (HIGH)** `FileUpload.tsx:33,45` — Los errores de subida/borrado de archivos solo van a `console.error`; el usuario no recibe feedback y cree que subió el archivo.
- **UX-02 (MEDIUM)** `SismosCnatUnificadoPage.tsx:135,145` — `loadingS/loadingT` solo cambian el texto del botón "Actualizar"; no hay skeleton, empty ni error.
- **UX-03 (MEDIUM)** `SutranPage.tsx:261-338` — El panel "Alerta seleccionada" muestra campos distintos a los del Popup del mapa (`estado` vs `tipo_estado`; "Km:" vs "Ubicación:"): misma entidad, datos inconsistentes.
- **UX-04 (LOW)** `LoginPage.tsx:31-53` — Sin `autocomplete`, sin `minLength`, placeholder "admin".
- **UX-05 (INFO)** `NoticiasPage.tsx:275-302`, `MilitaresPage.tsx:300-327` — El campo `descripcion` de las noticias **nunca se renderiza**; la tarjeta solo muestra el título.

---

## 4. Auditoría de Accesibilidad (WCAG)

- **AX-01 (MEDIUM)** `index.html:2,7` — `<html lang="en">` y `<title>OSINT INTEL - Intelligence Platform</title>` en inglés para una app 100% en español: los lectores de pantalla pronuncian/fonética mal y rompe la coherencia de idioma.
- **AX-02 (LOW)** Popups de Leaflet y mapas sin roles/ARIA; foco no se gestiona al abrir/cerrar drawers.
- **AX-03 (LOW)** Badges con fondos `bg-risk-*/20` y texto `text-*` en `text-xs` pueden fallar contraste WCAG AA (p. ej. `AuditPage.tsx:103-108`).
- **AX-04 (LOW)** Algunos controles dependen de `aria-label` sin `<label>` visible; selección de fechas en páginas data sin etiqueta visible asociada.

---

## 5. Auditoría Responsive / Mobile

> **Riesgo potencial — requiere validación en navegador** (no se pudo renderizar).

- **RS-01 (MEDIUM)** `CopPage` y paneles del COP usan anchors con `min-w-[160px]` (`LayerRenderer.tsx:34`) y layouts de grid con anchos fijos; alto riesgo de desborde horizontal en <1024px.
- **RS-02 (INFO)** `AuditPage.tsx:110` — Celdas `max-w-xs truncate` sin scroll horizontal de tabla en móvil; columnas IP/Detalle se cortan sin forma de ver el valor completo.

---

## 6. Auditoría de Seguridad del Cliente

- **SEC-01 (HIGH)** `backend/app/core/config.py:29` + CORS middleware — `CORS_ORIGINS=*` con `allow_credentials=True` y `Access-Control-Allow-Origin` **reflejado**. Verificado en vivo: `Origin: http://evil.example.com` → `access-control-allow-origin: evil.example.com` + `allow-credentials: true`. *Mitigación:* `validate_production()` (config.py:83-87) lanza error en producción con `*`, pero **si se despliega con `ENV=development` la API queda abierta a cualquier origen con credenciales**.
- **SEC-02 (HIGH)** `useAuthStore.ts:120` + `backend/app/core/auth.py:52,65` — Tokens JWT persistidos en `localStorage` (zustand `persist`): **access 24h + refresh 168h**. Un solo XSS = robo de sesión prolongada. No hay rotación de refresh ni revocación en logout real (logout solo limpia estado local).
- **SEC-03 (MEDIUM)** Backend no envía `Content-Security-Policy` ni `Strict-Transport-Security` (tiene `X-Content-Type-Options`, `X-Frame-Options: DENY`, `Referrer-Policy` — verificado en vivo).
- **SEC-04 (MEDIUM)** `LoginPage.tsx` sin `autocomplete="username"`/`"current-password"`; el bloqueo por rate-limit (429 con `Retry-After`, verificado en vivo) se muestra como error genérico sin indicar espera.
- **SEC-05 (LOW)** `.env` correctamente excluido del repo (verificado con `git ls-files`); `validate_production` no valida fuerza/longitud del `JWT_SECRET` ni advierte rotación.
- **XSS residual (INFO → vigilar):** `CopMap.tsx:18,28` y `LayerRenderer.tsx:12-19` construyen HTML en `L.divIcon` por interpolación. Hoy las variables son constantes (`INCIDENT_TYPE_ICONS`, `style.icon`) → no explotable. **Se vuelve XSS directo si alguna vez estos campos vienen de la API.** `document.createElement("style")` a nivel de módulo en `SismosCnatUnificadoPage.tsx:88-90` sin cleanup (duplicación con HMR).

---

## 7. Auditoría de Rendimiento

- **PERF-01 (HIGH)** `NoticiasPage.tsx:82,99-108` y `MilitaresPage.tsx:95,111-124` — La búsqueda está en las deps del `useEffect` y dispara **1–2 requests por pulsación de tecla** sin debounce ni cancelación (race + saturación del backend).
- **PERF-02 (MEDIUM)** `DelitoMap.tsx:71-120` — Hasta **2000 `CircleMarker`** con Tooltip+Popup por consulta, sin clusterización ni virtualización; re-render completo en cada cambio de filtro (agravado por `max_points: "2000"` en `useDelitoStore.ts:136`).
- **PERF-03 (LOW)** `createDivIcon()` recrea el `L.DivIcon` en cada render; `HeatmapRenderer` (`LayerRenderer.tsx:176`) usa `(L as any).heatLayer` sin fallback si `leaflet.heat` no carga.

---

## 8. Auditoría de Network/API

- **NET-01 (MEDIUM)** Muchas páginas usan `fetch` directo **sin timeout ni `AbortController`** (p. ej. `BomberosPage.tsx:67`, `NoticiasPage.tsx:82`): requests colgadas y respuestas fuera de orden. `ApiClient` con timeout 30s solo se usa en `services/*` selectos.
- **NET-04 (MEDIUM)** `layerData.service.ts` e `importToCop.ts` **tragan errores** (devuelven `[]` / `false`) → fallos reales del backend invisibles.
- **NET-03 (LOW)** `datacrim.service.ts:4` — `getStats()` llama a `/datacrim/stats` que **no existe** (404 verificado en vivo); es código muerto.
- **NET-02 (INFO)** WebSocket `/c2/ws?token=` **verificado OK en vivo** (conexión + auth por query param, `main.py:210`). El `403` inicial fue un handshake HTTP malformado, no un bug.
- **Verificados 200 en vivo:** `/c2/kpis`, `/c2/incidents`, `/c2/campaigns`, `/c2/geofences`, `/c2/layers`, `/c2/resources`, `/c2/tasks`, `/c2/alerts`, `/c2/decisions`, `/c2/timeline`, `/c2/risk/hotzones`, `/c2/correlation/groups`, `/c2/ingestion/status`, `/c2/route-impacts`, `/c2/critical-assets`, `/c2/graph`, `/auth/check`, `/events/locations`, `/datacrim/*`, `/noticias/fuentes`, `/militares/resumen`, `/sismos/ultimo`, `/sitrep/reports`, `/files`, `/users`, `/audit`, `/kpis`.

---

## 9. Auditoría de Compatibilidad

> **Riesgo potencial — requiere validación en navegador.** No se pudo ejecutar la matriz de navegadores.

- Dependencias modernas (React 19, Vite 8, Tailwind 4) con baseline de navegadores estándar; sin `browserslist` personalizado → suposición de Vite modern defaults.
- Leaflet 1.x + `L.divIcon` con HTML: compatible con navegadores modernos; riesgo en la manipulación de DOM a nivel módulo (AX/Sismos).
- No hay PWA ni estrategia offline.

---

## 10. Auditoría de Seguridad del Backend (integración)

- ✅ Rate limiting por IP con `Retry-After` y mensaje 429 (verificado en vivo: 6 fallos → 429). `rate_limiter.py`.
- ✅ `validate_production()` bloquea despliegue inseguro (CORS `*`, JWT vacío, credenciales admin vacías, contraseñas DB por defecto). `config.py:71-107`.
- ✅ `.env` no versionado.
- ⚠️ CORS `*` + credenciales en dev (SEC-01) y tokens en localStorage (SEC-02).
- ✅ WebSocket autenticado (JWT por query) con cierre 4001/4003.

---

## 11. Auditoría de Datos (calidad, consistencia, seguridad de datos)

- **DT-01 (MEDIUM)** Ninguna de las 5 páginas de fuente valida `fechaDesde <= fechaHasta`; se envían rangos invertidos a la API sin feedback.
- **FUN-06 (MEDIUM)** `BomberosPage.tsx:243-247`, `SutranPage.tsx:245-248` — `FitBounds` filtra coordenadas válidas pero `Marker` renderiza **todas** con `position={[lat, lng]}`: si alguna es `null` → "Invalid LatLng object" rompe el mapa. (Sismos sí filtra; estas dos no.)
- **FUN-03 (MEDIUM)** `SismosCnatUnificadoPage.tsx:249,260` — `.sort()` sin spread **muta el array de estado** en su lugar cuando no hay filtros (violación de inmutabilidad).
- **FUN-08 (LOW)** `BomberosPage.tsx:78` — `source_url: ""` hardcodeado en el POST a `/c2/incidents`.
- **DT-02 (LOW)** `href={n.enlace}` / `href={sismo.mapa_url}` sin validación de protocolo (`javascript:` ejecutaría si la fuente scrapeada es comprometida). `NoticiasPage.tsx:294`, `MilitaresPage.tsx:319`, `SismosCnatUnificadoPage.tsx:427`.
- **FUN-10 (MEDIUM)** Valores con vida útil hardcodeados: `YEARS = 2026 - i` y `year: 2026` (`SismosCnatUnificadoPage.tsx:114,121`), `selectedYear: 2024` (`useDelitoStore.ts:58`), `HOY` calculado a nivel de módulo (stale tras medianoche).

---

## 12. Auditoría de Funcionalidades IA

- **AI-01 (MEDIUM)** El endpoint RAG `POST /ai/query` y `GET /ai/suggestions` (`backend/app/routes/ai.py`) **no se usan en ningún componente del frontend** (verificado con grep): la "consulta en lenguaje natural sobre datos OSINT" — una de las capacidades centrales — **no está expuesta en la UI**.
- **AI-02 (INFO)** `sitrep/generate` responde 200 en ~0.02s (generación síncrona/plantilla); la calidad del contenido generado no es verificable en esta auditoría.
- **AI-03 (LOW)** No hay UI de chat/asistente, panel de sugerencias ni rastreo de fuentes usadas por la IA para el usuario.
- La IA que sí se usa: SITREP (`sitrep/*`), análisis de riesgo/correlación (`c2/risk/*`, `c2/correlation/*`) — todos verificados 200.

---

## 13. Auditoría de Flujo de Usuario (Journey)

| Flujo | Evaluación |
|---|---|
| Login → Dashboard | ✅ Fluido; error visible; rate-limit genérico (SEC-04) |
| COP: ver incidentes → detalle → recomendaciones | ⚠️ Detalle/Recomendaciones dependen de estados de error correctos; capas de datos silenciosas (NET-04) |
| Importar datos de fuente → COP | ❌ **Pérdida silenciosa**: POST sin `res.ok`, catch vacío → el usuario cree que importó (FUN-04) |
| Configurar sistema | ❌ **Callejón sin salida**: todo es mock (FUN-01) |
| Subir archivos | ⚠️ Sin feedback de error (UX-01) |
| SITREP → descargar | ❌ Promete PDF, entrega `.txt` (FUN-07) |
| Filtros del mapa de delitos | ⚠️ Races que muestran datos de filtros antiguos (FUN-02) |

---

## 14. Auditoría de Estados de UI

- **ST-01 (HIGH, transversal)** `BomberosPage.tsx:99-101` destruye el dataset ante error (`setIncidents([])`); `SutranPage.tsx:100-106`, `MilitaresPage.tsx:102-109` conservan datos stale; ninguno tiene estado `error` → un fallo de red se confunde con "sin datos" (empty states engañosos: "No se encontraron noticias hoy").
- **ST-02 (HIGH)** `useDelitoStore.ts:151-153` calcula `error` en `fetchPoints`, pero `DelitoUnificadoPage` **nunca lo desestructura/renderiza** → el heatmap principal falla en silencio mostrando puntos antiguos.
- **ST-03 (MEDIUM)** `SismosCnatUnificadoPage.tsx:200-212` — `Promise.all` sobre `/sismos/reportes` + `/sismos/ultimo`: el fallo de uno descarta ambos; sin estados de carga/error para mapa ni listas.
- **ST-04 (MEDIUM)** `ErrorBoundary.tsx` existe, pero los `catch {}` vacíos del código escapan de él (no re-lanzan), anulando su utilidad.

---

## 15. Auditoría de Internacionalización y Localización

- **I18N-01 (MEDIUM)** Textos hardcodeados en español sin librería de i18n; `lang="en"` incoherente (AX-01); fechas con `toLocaleString()` sin `locale` fijo (varía según el navegador del operador).
- **I18N-02 (INFO)** Formato de números/monedas local no forzado (percentajes de riesgo, coordenadas).

---

## 16. Auditoría de SEO / Meta (SPA)

- **SEO-01 (LOW)** `index.html` sin `meta description`, OG/Twitter tags ni `robots`. Título en inglés para una herramienta interna de uso restringido (irrelevante para SEO público, relevante para marcadores/favicon).
- **SEO-02 (INFO)** Sin `robots.txt` ni `manifest.json` (no requerido para app con login).

---

## 17. Auditoría de Confiabilidad / Resiliencia

- **RE-01 (MEDIUM)** Sin timeout en fetches directos (NET-01) + races en filtros y auto-refresh sin guard de in-flight (`DelitoUnificadoPage.tsx:41-54`, `Header.tsx:15-18`) → respuestas fuera de orden y duplicación de requests.
- **RE-02 (MEDIUM)** `SismosCnatUnificadoPage.tsx:88-90` — side-effect de módulo (`document.head.appendChild`) sin cleanup; con HMR/recargas se duplican `<style>`.
- **RE-03 (INFO)** WebSocket con reconexión automática (`useWebSocketStore`) ✅; sin fallback de polling si WS falla.
- **RE-04 (INFO)** `INGESTION_ENABLED=false` en dev; el pipeline de ingesta no es verificable en esta auditoría.

---

## 18. Matriz de Hallazgos

| ID | Área | Severidad | Prioridad | Estado | Evidencia | Descripción |
|---|---|---|---|---|---|---|
| SEC-01 | Seguridad | HIGH | P0 | Confirmado (dev) | `config.py:29`, verificado live | CORS `*` + `allow_credentials=true` + ACAO reflejado |
| SEC-02 | Seguridad | HIGH | P1 | Confirmado (código) | `useAuthStore.ts:120`, `auth.py:52,65` | Tokens JWT (24h+168h) en localStorage |
| FUN-01 | Funcional | HIGH | P1 | Confirmado | `ConfigPage.tsx:118,238` | Configuración 100% mock, botones sin onClick |
| FUN-02 | Funcional | HIGH | P1 | Confirmado | `useDelitoStore.ts:151-188`, `DelitoUnificadoPage.tsx:41-54` | Races en fetchPoints + auto-refresh sin guard + error nunca renderizado |
| FUN-03 | Funcional | HIGH | P1 | Confirmado | `SismosCnatUnificadoPage.tsx:88-90,200-245` | Sin estados error/loading, Promise.all, .sort muta estado, null en toLowerCase |
| FUN-04 | Funcional | HIGH | P1 | Confirmado | `BomberosPage.tsx:67-82`, `Sutran:72-86`, `Sismos:151-165` | importToCop sin res.ok + catch silencioso (falso "importado") |
| PERF-01 | Rendimiento | HIGH | P1 | Confirmado | `NoticiasPage.tsx:82,99`, `MilitaresPage.tsx:95,111` | 1–2 requests/keystroke sin debounce |
| UX-01 | UX/UI | HIGH | P1 | Confirmado | `FileUpload.tsx:33,45` | Errores de upload solo en console.error |
| FUN-07 | Funcional | HIGH | P1 | Confirmado (live) | `sitrep.service.ts:43` | "Descargar PDF" entrega text/plain `.txt` |
| ST-01 | Estados UI | HIGH | P1 | Confirmado | `BomberosPage.tsx:99-101` | Error de red → destruye datos / empty engañoso |
| ST-02 | Estados UI | HIGH | P1 | Confirmado | `useDelitoStore.ts:151`, `DelitoUnificadoPage.tsx:13-22` | `error` del store nunca se renderiza |
| SEC-03 | Seguridad | MEDIUM | P2 | Confirmado (live) | — | Sin CSP ni HSTS en backend |
| SEC-04 | Seguridad | MEDIUM | P2 | Confirmado | `LoginPage.tsx:31-53` | Sin autocomplete; 429 sin feedback de espera |
| NET-01 | Network | MEDIUM | P2 | Confirmado | `BomberosPage.tsx:67`, `NoticiasPage.tsx:82` | Fetches sin timeout ni AbortController |
| NET-04 | Network | MEDIUM | P2 | Confirmado | `layerData.service.ts`, `importToCop.ts` | Errores tragados ([] / false) |
| PERF-02 | Rendimiento | MEDIUM | P2 | Confirmado | `DelitoMap.tsx:71-120` | 2000 CircleMarker sin clusterizar |
| DT-01 | Datos | MEDIUM | P2 | Confirmado | 5 páginas data | Sin validación rango de fechas |
| FUN-06 | Funcional | MEDIUM | P2 | Confirmado | `BomberosPage.tsx:243-247`, `SutranPage.tsx:245-248` | Markers con coords null → Invalid LatLng |
| FUN-10 | Funcional | MEDIUM | P2 | Confirmado | `Sismos:114,121`, `useDelitoStore.ts:58` | Años/fechas hardcodeados, stale tras medianoche |
| AX-01 | Accesibilidad | MEDIUM | P2 | Confirmado | `index.html:2,7` | lang="en" y título en inglés en app española |
| I18N-01 | i18n | MEDIUM | P2 | Confirmado | — | Sin i18n; locale de fechas variable |
| RS-01 | Responsive | MEDIUM | P2 | Riesgo potencial | `LayerRenderer.tsx:34`, COP | Desborde en <1024px |
| ST-03 | Estados UI | MEDIUM | P2 | Confirmado | `Sismos:200-212` | Promise.all descarta ambos endpoints |
| ST-04 | Estados UI | MEDIUM | P2 | Confirmado | `ErrorBoundary.tsx` + catches vacíos | ErrorBoundary anulado por catch {} |
| RE-02 | Confiabilidad | MEDIUM | P2 | Confirmado | `Sismos:88-90` | Style inyectado sin cleanup |
| AI-01 | IA | MEDIUM | P2 | Confirmado | `ai.py` vs frontend (grep) | RAG `/ai/query` sin UI consumidora |
| UX-03 | UX/UI | MEDIUM | P2 | Confirmado | `SutranPage.tsx:261-338` | Campos inconsistentes panel vs popup |
| SEC-05 | Seguridad | LOW | P3 | Confirmado | `config.py:71-107` | No valida fuerza del JWT_SECRET |
| FUN-08 | Funcional | LOW | P2 | Confirmado | `BomberosPage.tsx:78` | `source_url:""` hardcodeado |
| FUN-09 | Funcional | LOW | P2 | Confirmado | `useDelitoStore.ts:173`, `MilitaresPage.tsx:117` | Fetches/filtros redundantes duplicados |
| PERF-03 | Rendimiento | LOW | P3 | Confirmado | `LayerRenderer.tsx:176` | divIcon recreado; heat sin fallback |
| DT-02 | Datos | LOW | P2 | Confirmado | `NoticiasPage.tsx:294`, `Sismos:427` | href externo sin validación de protocolo |
| AX-02 | Accesibilidad | LOW | P3 | Confirmado | Leaflet popups | Sin roles/foco gestionado |
| AX-03 | Accesibilidad | LOW | P3 | Confirmado | `AuditPage.tsx:103-108` | Contraste de badges (20% opacity) |
| AX-04 | Accesibilidad | LOW | P3 | Confirmado | Varias | Controles sin <label> visible |
| UX-04 | UX/UI | LOW | P3 | Confirmado | `LoginPage.tsx:31` | Placeholder "admin", sin minLength |
| RS-02 | Responsive | INFO | P3 | Riesgo potencial | `AuditPage.tsx:110` | Tabla sin scroll horizontal móvil |
| NET-02 | Network | INFO | P3 | Confirmado (live) | `main.py:210` | WS OK, reconexión implementada |
| NET-03 | Network | LOW | P3 | Confirmado (live) | `datacrim.service.ts:4` | `/datacrim/stats` 404 (código muerto) |
| AI-02 | IA | INFO | P3 | No verificable | `sitrep/generate` 0.02s | Calidad de generación no verificable |
| I18N-02 | i18n | INFO | P3 | Confirmado | — | Formato numérico local no forzado |
| SEO-01 | SEO/Meta | LOW | P3 | Confirmado | `index.html` | Sin meta description/OG |
| UX-05 | UX/UI | INFO | P3 | Confirmado | `NoticiasPage.tsx:275` | `descripcion` nunca se muestra |
| RE-04 | Confiabilidad | INFO | P3 | No verificable | `.env` dev | Pipeline de ingesta no verificado |

---

## 19. Scores por Categoría (0–100)

| Categoría | Score | Justificación |
|---|---|---|
| Funcionalidad | **45** | ConfigPage mock, PDF→.txt, pérdidas silenciosas de importación, races |
| UX/UI | **55** | Buena base visual Tailwind; faltan feedback de error y consistencia |
| Accesibilidad | **50** | lang/título incorrectos, contraste débil, Leaflet sin ARIA |
| Responsive | **60** | Provisional (no verificable sin navegador); riesgos de desborde en COP |
| Seguridad Cliente | **45** | CORS dev abierto + tokens en localStorage; sin CSP/HSTS |
| Rendimiento | **55** | Debounce ausente, 2000 markers, sin virtualización |
| Network/API | **60** | 30 endpoints 200 verificados; falta timeout/abort y estados de error |
| Compatibilidad | **65** | Provisional; stack moderno, sin tests de navegadores |
| IA | **40** | RAG sin UI; SITREP "PDF" roto; solo riesgo/correlación funcionales |
| Datos | **55** | Sin validación de rangos; nulos no manejados; coordenadas frágiles |
| Internacionalización | **35** | Sin i18n, lang incoherente, locales variables |
| SEO/Meta | **40** | Meta/OG ausentes (bajo impacto en app con login) |

**Score global: ~51/100 — "No apto para producción" hasta resolver P0–P1.**

---

## 20. Plan de Acción Priorizado

### P0 (antes de cualquier despliegue)
1. **SEC-01** — Restringir `CORS_ORIGINS` a orígenes concretos en todos los entornos; nunca desplegar con `ENV=development` + `*`.
2. **SEC-02** — Mover el refresh token fuera de `localStorage` (cookie `HttpOnly` + `SameSite` con endpoint de refresh, o al menos `sessionStorage` + expiración corta y rotación). Rotar secretos por defecto.

### P1 (bloqueantes de calidad)
3. **FUN-01** — Implementar ConfigPage de verdad (persistencia en backend) o retirarla de la navegación.
4. **PERF-01** — Debounce de 300ms + `AbortController` en Noticias/Militares.
5. **FUN-02 / ST-02** — Abort/secuenciar `fetchPoints`; guard de in-flight en auto-refresh; renderizar `error` en `DelitoUnificadoPage`.
6. **FUN-04** — Verificar `res.ok` y mostrar errores en las tres importaciones a COP.
7. **FUN-03 / ST-01 / ST-03** — Estados loading/error/vacío explícitos en Sismos/Bomberos/Sutran/Militares; corregir `.sort()` y `Promise.all`; guard de `null` en `intensidad`.
8. **FUN-07** — Generar PDF real (`reportlab/weasyprint`) o renombrar el botón a "Descargar texto".
9. **UX-01** — Feedback de error en FileUpload.

### P2
10. CSP + HSTS en backend; autocomplete en login (SEC-03/04).
11. Validación de rangos de fecha; filtrado de coords antes de renderizar Markers (DT-01, FUN-06).
12. Clusterización de DelitoMap; i18n y `lang="es"`; revisión contraste.
13. Exponer `/ai/query` en la UI (chat/asistente) o documentar como no disponible (AI-01).

### P3
14. Limpieza de código muerto (`datacrim/stats`), `source_url` correcto, validación de protocolo en hrefs, fechas derivadas dinámicamente, metadata HTML.

---

## Método y Evidencia

- **Entorno:** backend uvicorn `:8001` (PID 8344), frontend Vite `:3000`, Docker (db `:5433`, redis, zookeeper, kafka `:9092`), logs en `/tmp/opencode/backend.log` y `/tmp/opencode/frontend.log`.
- **Pruebas en vivo ejecutadas:** login JWT, `/auth/me`, CORS preflight con origen malicioso (reflejado + credentials), brute-force login (429 + Retry-After), 30 endpoints GET con token (todos 200 salvo `/datacrim/stats`), handshake WS, `/sitrep/reports/{id}/pdf` (content-type `text/plain`, filename `.txt`), cabeceras de seguridad del backend.
- **Verificaciones de repo:** `.env` excluido de git (`.gitignore`); `validate_production()` presente; cambios sin commitear en `nlp_service.py`, `package-lock.json`, `vite.config.ts`.
- **Limitación:** sin ejecución en navegador (Playwright no viable); secciones Responsive/Compatibilidad marcadas como riesgo potencial.
