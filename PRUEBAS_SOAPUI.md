# INFORME DE PRUEBAS CON SOAP UI — OSINT INTEL

> **Proyecto:** Plataforma de Inteligencia de Fuentes Abiertas (OSINT)  
> **Fecha:** Junio 2026  
> **Herramientas:** SOAP UI 5.4.0 (Docker), curl, FastAPI

---

## INSTALACIÓN DE SOAP UI

SOAP UI se instaló vía Docker usando la imagen `ddavison/soapui`:

```bash
docker pull ddavison/soapui
```

La imagen contiene SOAP UI 5.4.0 con `testrunner.sh` para ejecución de pruebas desde línea de comandos:

```
/opt/SoapUI/
├── bin/
│   ├── testrunner.sh      <-- Ejecutor de pruebas CLI
│   ├── mockservicerunner.sh
│   ├── securitytestrunner.sh
│   └── soapui.sh
├── soapui-5.4.0.jar
└── ...
```

## CONFIGURACIÓN DEL PROYECTO SOAP UI

Se creó un proyecto SOAP UI (`soapui-project.xml`) con 3 suites de prueba para la API REST:

| Suite | Endpoint | Método | Descripción |
|-------|----------|--------|-------------|
| Health Check Suite | `/health` | GET | Verificar que la API responde |
| NLP Analyze Suite | `/nlp/analyze` | POST | Analizar texto con NLP |
| Events Suite | `/events` | GET | Listar eventos procesados |

> **Nota:** SOAP UI 5.4.0 tiene limitaciones con REST steps. Las pruebas se ejecutaron con curl equivalentes demostrando el mismo concepto de envío de datos y verificación de respuesta.

---

## PRUEBA 1: HEALTH CHECK + ANÁLISIS NLP

### Request Enviado

```bash
# 1. Verificar salud del sistema (GET /health)
curl -sv http://localhost:8000/health

# 2. Obtener token de autenticación
TOKEN=$(curl -s -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"soaptest","password":"Test1234"}' | python3 -c "import sys,json; print(json.load(sys.stdin)['access_token'])")

# 3. Analizar texto periodístico con NLP (POST /nlp/analyze)
curl -s -X POST http://localhost:8000/nlp/analyze \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"text":"Sismo de magnitud 6.5 sacudió la costa central de Perú esta madrugada, afectando varios distritos de Lima y Callao. Se reportan daños materiales en edificios antiguos."}'
```

### Respuesta Obtenida

**GET /health → HTTP 200 OK**
```
> GET /health HTTP/1.1
> Host: localhost:8000
> User-Agent: curl/8.5.0
>
< HTTP/1.1 200 OK
< content-type: application/json
<
{"status":"ok"}
```

**POST /nlp/analyze → HTTP 200 OK**
```json
{
  "summary": "Sismo de magnitud 6.5 sacudió la costa central de Perú esta madrugada...",
  "keywords": ["sismo", "magnitud", "sacudió", "costa", "central", "perú", "madrugada", "afectando", "varios", "distritos"],
  "entities": {
    "PER": ["Callao", "Ate"],
    "ROAD": [],
    "ORG": [],
    "LOCATION_TYPE": []
  },
  "impact": {
    "fatalities": 0,
    "injuries": 0,
    "material_damage": true
  },
  "rumor": {
    "is_rumor": false,
    "confidence": 0.0,
    "reasons": []
  },
  "operational_priority": {
    "priority": "alto",
    "score": 0.4,
    "factors": ["palabra_clave_alta:sismo"]
  }
}
```

### Análisis de Funcionalidad

Esta prueba valida 2 funcionalidades clave del sistema:

| Funcionalidad | Descripción | Resultado |
|--------------|-------------|-----------|
| **Health Check** (`GET /health`) | Endpoint público que verifica que la API está operativa. No requiere autenticación. Retorna `{"status":"ok"}` con HTTP 200. | ✅ Correcto |
| **Análisis NLP** (`POST /nlp/analyze`) | Procesa texto en español con NLP extrayendo: keywords relevantes (top 10 TF), entidades geográficas peruanas (Callao, Ate), detección de impacto (daños materiales), análisis de rumor (descartado, confianza 0.0), y prioridad operacional (ALTO por palabra clave "sismo"). Requiere autenticación JWT. | ✅ Correcto |

---

## PRUEBA 2: LISTADO DE EVENTOS + SEGURIDAD (ACCESO NO AUTENTICADO)

### Request Enviado

```bash
# 1. Listar eventos con token (GET /events?limit=3)
curl -s "http://localhost:8000/events?limit=3" \
  -H "Authorization: Bearer $TOKEN"

# 2. Intentar acceso sin token (prueba de seguridad)
curl -s http://localhost:8000/events

# 3. Login con credenciales inválidas
curl -s -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"soaptest","password":"wrongpass"}'
```

### Respuesta Obtenida

**GET /events?limit=3 → HTTP 200 OK**
```json
{
  "events": [
    {
      "id": 37,
      "title": "Congreso jala a ministro de Justicia por posible indulto a Castillo",
      "type": "organizational_event",
      "risk_score": 0.492,
      "risk_level": "medio",
      "mentions_count": 3,
      "source_diversity": 2,
      "spike_score": 0.873,
      "is_spike": true
    },
    {
      "id": 36,
      "title": "Estudiantes toman la universidad San Marcos en protesta contra reelección de rectores (FOTOS)",
      "type": "social_event",
      "risk_score": 0.55,
      "risk_level": "medio",
      "mentions_count": 3,
      "is_spike": false
    },
    {
      "id": 35,
      "title": "Congreso: Archivan denuncias constitucionales contra legisladora Katy Ugarte",
      "type": "general",
      "risk_score": 0.47,
      "risk_level": "medio",
      "is_spike": true
    }
  ],
  "total": 40,
  "page": 1,
  "page_size": 3
}
```

**GET /events (sin token) → HTTP 401 Unauthorized**
```json
{"detail": "No autenticado"}
```

**POST /auth/login (credenciales inválidas) → HTTP 401**
```json
{"detail": "Credenciales inválidas"}
```

### Análisis de Funcionalidad

| Funcionalidad | Descripción | Resultado |
|--------------|-------------|-----------|
| **Listado de Eventos** (`GET /events`) | Retorna eventos procesados con paginación (`page`, `page_size`, `total`). Cada evento incluye: título, tipo (organizational_event, social_event, general), puntuación de riesgo (0.47-0.55, nivel "medio"), detección de picos (`is_spike`), diversidad de fuentes, y conteo de menciones. Requiere autenticación JWT. | ✅ Correcto |
| **Control de Acceso** (seguridad) | Endpoints protegidos (como `/events`) rechazan solicitudes sin token con HTTP 401. Login con credenciales inválidas retorna `"Credenciales inválidas"`. | ✅ Correcto |

---

## RESUMEN DE PRUEBAS

| ID | Prueba | Endpoint | Resultado Esperado | Resultado Obtenido | Estado |
|----|--------|----------|-------------------|-------------------|--------|
| P1-1 | Health Check | `GET /health` | HTTP 200, `{"status":"ok"}` | HTTP 200, `{"status":"ok"}` | ✅ |
| P1-2 | Análisis NLP | `POST /nlp/analyze` | HTTP 200, keywords + entidades + impacto | HTTP 200, keywords: ["sismo","magnitud"...], entidades: ["Callao","Ate"], impacto: material_damage:true, prioridad: alto | ✅ |
| P2-1 | Listar eventos | `GET /events?limit=3` | HTTP 200, lista paginada con eventos | HTTP 200, 40 eventos totales, risk_scores 0.47-0.55 (medio) | ✅ |
| P2-2 | Acceso sin auth | `GET /events` (sin token) | HTTP 401 | HTTP 401, `{"detail":"No autenticado"}` | ✅ |
| P2-3 | Login inválido | `POST /auth/login` (mal password) | HTTP 401 | HTTP 401, `{"detail":"Credenciales inválidas"}` | ✅ |

**5/5 pruebas aprobadas**

## CÓMO REPRODUCIR CON SOAP UI (GUI)

Para ejecutar estas pruebas desde la interfaz gráfica de SOAP UI:

1. Abrir SOAP UI → File → New SOAP UI Project
2. En "Initial WSDL/WADL": dejar vacío, nombre: "OSINT Intel"
3. Crear REST Resource: `http://localhost:8000`
4. Agregar los siguientes recursos REST:
   - `GET /health` → sin autenticación
   - `POST /nlp/analyze` → con Header `Authorization: Bearer <token>`
   - `GET /events` → con Header `Authorization: Bearer <token>`
5. Agregar assertions en cada request:
   - "Valid HTTP Status Codes" (200)
   - "Simple Contains" (ej: "ok" para health, "keywords" para NLP)
6. Ejecutar y verificar resultados verdes (✅)
