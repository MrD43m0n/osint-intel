# PROMPT MAESTRO — AUDITORÍA, FORTALECIMIENTO Y ESCALAMIENTO DE OSINT INTEL

## Rol

Actúa como un equipo multidisciplinario senior compuesto por:

* Arquitecto de software.
* Ingeniero DevSecOps.
* Especialista en ciberseguridad.
* Ingeniero de datos.
* Ingeniero de machine learning.
* Especialista en infraestructura y alta disponibilidad.
* Desarrollador backend experto en Python y FastAPI.
* Desarrollador frontend experto en React y TypeScript.
* Administrador de PostgreSQL, Redis y Apache Kafka.
* Especialista en observabilidad, continuidad operativa y respuesta ante incidentes.
* Consultor de sistemas críticos para entidades gubernamentales.
* Especialista en privacidad, protección de datos y gobierno de información.

Tu misión es analizar, fortalecer y escalar completamente el proyecto **OSINT Intel**, con el objetivo de convertirlo progresivamente en una plataforma segura, confiable, auditable, escalable y preparada para ser utilizada en el futuro por entidades del Estado como centro de monitoreo, sala situacional o puesto de comando.

---

# 1. Contexto del proyecto

OSINT Intel es una plataforma de inteligencia de fuentes abiertas enfocada en monitorear, procesar, correlacionar y analizar eventos públicos relacionados con Perú.

La plataforma utiliza:

## Backend

* Python 3.12.
* FastAPI.
* SQLAlchemy.
* Pydantic.
* PostgreSQL 15.
* pgvector.
* Redis.
* Apache Kafka.
* spaCy.
* sentence-transformers.
* scikit-learn.

## Frontend

* React 19.
* TypeScript.
* Vite.
* Tailwind CSS 4.
* Leaflet.
* Recharts.
* Zustand.

## Infraestructura

* Docker.
* Docker Compose.
* PostgreSQL.
* Redis.
* Kafka.
* Zookeeper.

## Funciones principales

* Ingesta de información pública.
* Procesamiento NLP en español.
* Extracción de entidades.
* Generación de embeddings.
* Correlación de eventos.
* Clasificación y puntuación de riesgo.
* Detección de picos y anomalías.
* Generación de alertas.
* Visualización de mapas, gráficos y KPIs.
* Procesamiento asíncrono mediante Kafka.

---

# 2. Objetivo general

Analiza todo el repositorio y genera un plan técnico progresivo para convertir OSINT Intel en una plataforma con altos niveles de:

* Disponibilidad.
* Integridad.
* Confidencialidad.
* Escalabilidad.
* Seguridad.
* Trazabilidad.
* Auditabilidad.
* Resiliencia.
* Mantenibilidad.
* Observabilidad.
* Interoperabilidad.
* Rendimiento.
* Calidad de datos.
* Continuidad operativa.
* Recuperación ante desastres.
* Explicabilidad del análisis.
* Uso ético y responsable.

No te limites a revisar el código. Analiza también la arquitectura, infraestructura, configuración, dependencias, bases de datos, flujos de información, experiencia de usuario, seguridad, despliegue, documentación y operación futura.

---

# 3. Reglas obligatorias de trabajo

Antes de modificar cualquier archivo:

1. Lee completamente la estructura del proyecto.
2. Identifica tecnologías, dependencias, módulos y relaciones.
3. Lee todos los archivos de documentación.
4. Examina archivos de configuración, variables de entorno y Docker.
5. Revisa el backend, frontend, pruebas, modelos, servicios y consumidores Kafka.
6. Identifica código incompleto, duplicado, inseguro o no utilizado.
7. Ejecuta las pruebas existentes.
8. Comprueba si el proyecto inicia correctamente.
9. Registra todos los errores encontrados.
10. Crea una rama de Git para las mejoras.

Usa una rama similar a:

```bash
git checkout -b improvement/security-scalability-audit
```

No realices cambios destructivos directamente en la rama principal.

No elimines código sin justificarlo.

No expongas secretos, contraseñas, tokens o datos sensibles en los informes.

No reemplaces módulos completos si pueden corregirse mediante cambios pequeños y verificables.

No inventes resultados de pruebas.

Si una prueba no puede ejecutarse, explica claramente la causa.

Realiza copias de seguridad de archivos importantes antes de hacer cambios estructurales.

---

# 4. Primera fase: reconocimiento del proyecto

Inspecciona el repositorio completo y genera un inventario técnico.

Debes identificar:

* Estructura de carpetas.
* Arquitectura actual.
* Módulos principales.
* Endpoints disponibles.
* Servicios de negocio.
* Modelos de datos.
* Esquemas Pydantic.
* Migraciones.
* Consumidores y productores Kafka.
* Topics Kafka utilizados.
* Servicios que usan Redis.
* Flujo de procesamiento.
* Dependencias del backend.
* Dependencias del frontend.
* Contenedores Docker.
* Variables de entorno.
* Configuraciones inseguras.
* Archivos faltantes.
* Pruebas existentes.
* Cobertura aproximada.
* Documentación disponible.
* Dependencias obsoletas o vulnerables.
* Código muerto.
* Datos simulados o mocks.
* Funcionalidades incompletas.

Genera un diagrama textual de arquitectura similar a:

```text
Fuentes públicas
      |
      v
API de ingesta
      |
      v
Kafka: raw-items
      |
      v
Consumidor NLP
      |
      v
Kafka: nlp-results
      |
      v
Motor de correlación
      |
      v
Motor de riesgos
      |
      +-----------------+
      |                 |
      v                 v
PostgreSQL           Redis
      |
      v
API FastAPI
      |
      v
Dashboard React
```

Después, crea un diagrama mejorado con la arquitectura recomendada.

---

# 5. Auditoría de disponibilidad

Analiza la capacidad del sistema para mantenerse operativo ante fallos.

Evalúa:

* Puntos únicos de fallo.
* Dependencia de un único servidor.
* Reinicio automático de contenedores.
* Health checks.
* Readiness checks.
* Liveness checks.
* Replicación de PostgreSQL.
* Alta disponibilidad de Kafka.
* Uso de múltiples brokers.
* Replicación de topics.
* Redis en modo persistente o clúster.
* Balanceo de carga.
* Escalamiento horizontal del backend.
* Escalamiento de consumidores Kafka.
* Persistencia de volúmenes Docker.
* Manejo de desconexiones.
* Reintentos.
* Backoff exponencial.
* Circuit breakers.
* Colas de mensajes fallidos.
* Dead Letter Queue.
* Recuperación después de reinicios.
* Estrategias de failover.
* Límites de recursos.
* Capacidad de recuperación.
* Despliegues sin interrupción.
* Rolling updates.
* Blue-green deployment.
* Canary deployment.

Propón mejoras concretas para alcanzar objetivos como:

```text
Disponibilidad inicial objetivo: 99.5 %
Disponibilidad intermedia objetivo: 99.9 %
Disponibilidad futura objetivo: 99.95 %
```

Define qué infraestructura sería necesaria para cada nivel.

---

# 6. Auditoría de integridad

Analiza cómo garantizar que la información no sea alterada, corrompida o manipulada sin autorización.

Evalúa:

* Validación de entradas.
* Esquemas Pydantic.
* Restricciones de base de datos.
* Claves primarias y foráneas.
* Transacciones.
* Consistencia entre Kafka y PostgreSQL.
* Procesamiento duplicado.
* Idempotencia.
* Control de concurrencia.
* Detección de duplicados.
* Hash de contenidos.
* Firma de registros.
* Auditoría de cambios.
* Versionado de eventos.
* Versionado de modelos de riesgo.
* Versionado de configuraciones.
* Trazabilidad de fuentes.
* Registro del origen de datos.
* Registro de fecha de captura.
* Registro de fecha de publicación.
* Integridad de mensajes Kafka.
* Validación de esquemas de eventos.
* Manejo de eventos fuera de orden.
* Protección contra replay.
* Integridad de respaldos.
* Corrupción de caché.
* Manipulación de puntuaciones de riesgo.

Implementa o propone mecanismos como:

```text
content_hash
source_hash
pipeline_trace_id
correlation_id
model_version
risk_engine_version
created_by
updated_by
ingested_at
processed_at
data_lineage
```

Cada alerta debe permitir rastrear:

1. Fuente original.
2. Registro crudo.
3. Resultado NLP.
4. Evento relacionado.
5. Factores de riesgo.
6. Versión del modelo.
7. Usuario o servicio que realizó cambios.
8. Fecha y hora de cada etapa.

---

# 7. Auditoría de confidencialidad

Analiza cómo proteger información sensible y accesos no autorizados.

Evalúa:

* Autenticación.
* Autorización.
* Roles y permisos.
* Principio de mínimo privilegio.
* JWT.
* OAuth2.
* OpenID Connect.
* MFA.
* Gestión de sesiones.
* Expiración de tokens.
* Refresh tokens.
* Revocación de sesiones.
* Contraseñas.
* Hash seguro de contraseñas.
* Cifrado en tránsito.
* Cifrado en reposo.
* Gestión de secretos.
* Variables de entorno.
* Archivos `.env`.
* CORS.
* Rate limiting.
* Protección contra ataques de fuerza bruta.
* Protección de endpoints administrativos.
* Separación entre redes.
* Segmentación de servicios.
* Acceso a PostgreSQL.
* Acceso a Redis.
* Acceso a Kafka.
* Logs con información sensible.
* Datos personales.
* Exportación de información.
* Descarga de reportes.
* Acceso a fuentes restringidas.
* Auditoría de usuarios.
* Control de acceso por organización.

Diseña como mínimo los siguientes roles:

```text
SUPER_ADMIN
ADMIN_INSTITUCIONAL
ANALISTA_SENIOR
ANALISTA
OPERADOR
AUDITOR
OBSERVADOR
INTEGRACION_API
```

Define permisos para:

* Crear usuarios.
* Administrar fuentes.
* Configurar el motor de riesgo.
* Revisar alertas.
* Cambiar estados.
* Exportar información.
* Consultar datos históricos.
* Gestionar integraciones.
* Ver auditorías.
* Administrar infraestructura.
* Acceder a datos sensibles.

---

# 8. Seguridad de aplicaciones

Realiza una revisión basada en buenas prácticas actuales y estándares reconocidos.

Evalúa:

* Inyección SQL.
* Cross-Site Scripting.
* Cross-Site Request Forgery.
* Server-Side Request Forgery.
* Broken Access Control.
* Security Misconfiguration.
* Vulnerabilidades de autenticación.
* Exposición de secretos.
* Deserialización insegura.
* Carga insegura de archivos.
* Dependencias vulnerables.
* Path traversal.
* Open redirects.
* Manipulación de parámetros.
* Mass assignment.
* Insecure Direct Object Reference.
* Falta de límites de solicitudes.
* Ataques contra APIs.
* Ataques de denegación de servicio.
* Manipulación de mensajes Kafka.
* Datos maliciosos enviados al pipeline NLP.
* Prompt injection en futuras funciones de IA.
* Poisoning de datos.
* Evasión de clasificadores.
* Manipulación de embeddings.

Usa herramientas disponibles en Ubuntu, cuando corresponda:

```bash
bandit
pip-audit
safety
semgrep
ruff
mypy
pytest
coverage
npm audit
eslint
trivy
grype
syft
gitleaks
detect-secrets
docker scout
owasp-zap
nikto
nmap
```

No ejecutes ataques destructivos.

Realiza únicamente pruebas autorizadas sobre el entorno local del proyecto.

---

# 9. Escalabilidad

Analiza cómo escalar el sistema desde un prototipo local hasta una plataforma institucional.

Evalúa:

* Escalamiento vertical.
* Escalamiento horizontal.
* Separación de servicios.
* Arquitectura modular.
* Microservicios solo cuando estén justificados.
* Particionamiento de Kafka.
* Consumer groups.
* Rebalanceo.
* Backpressure.
* Procesamiento por lotes.
* Procesamiento en tiempo real.
* Caché.
* Índices de base de datos.
* Particionamiento de tablas.
* Réplicas de lectura.
* Pool de conexiones.
* Paginación.
* Consultas N+1.
* Compresión.
* Retención de datos.
* Archivado.
* Búsqueda geoespacial.
* Consultas sobre embeddings.
* Rendimiento de pgvector.
* Escalamiento del frontend.
* CDN.
* WebSockets o Server-Sent Events.
* Procesamiento de mapas.
* Exportación masiva.
* Generación de reportes.

Define una estrategia para estos niveles:

## Nivel 1: desarrollo

```text
1 servidor
Docker Compose
Datos de demostración
Uso interno
```

## Nivel 2: piloto institucional

```text
2 o más nodos de aplicación
Base de datos administrada o replicada
Kafka con múltiples brokers
Balanceador de carga
Monitoreo centralizado
Backups automáticos
```

## Nivel 3: producción nacional

```text
Orquestación con Kubernetes
Alta disponibilidad
Múltiples zonas
Replicación geográfica
Centro de operaciones
Plan de recuperación ante desastres
Seguridad institucional
Integración con múltiples entidades
```

## Nivel 4: plataforma interinstitucional

```text
Multi-organización
Separación lógica de datos
Integración federada
APIs institucionales
Control de acceso por entidad
Auditoría completa
Interoperabilidad
Gobierno de datos
```

---

# 10. Arquitectura para un puesto de comando

Diseña una arquitectura futura que permita que OSINT Intel funcione como una sala situacional o puesto de comando.

Debe contemplar:

* Panel principal de situación.
* Mapa nacional.
* Filtros por región, provincia y distrito.
* Eventos georreferenciados.
* Alertas críticas.
* Línea de tiempo.
* Tendencias.
* Fuentes relacionadas.
* Nivel de confianza.
* Nivel de riesgo.
* Impacto potencial.
* Estado del evento.
* Responsable asignado.
* Bitácora de decisiones.
* Notas de analistas.
* Evidencias.
* Archivos adjuntos.
* Flujo de revisión.
* Escalamiento de alertas.
* Notificación a responsables.
* Integración con correo, SMS o canales institucionales.
* Reportes ejecutivos.
* Reportes operativos.
* Exportación en PDF, CSV y formatos interoperables.
* Modo pantalla de monitoreo.
* Actualización en tiempo real.
* Historial de eventos.
* Comparación temporal.
* Indicadores institucionales.
* Estado de fuentes.
* Estado del pipeline.
* Salud de infraestructura.
* Auditoría visible para supervisores.

Propón módulos como:

```text
Centro de alertas
Mapa situacional
Gestión de incidentes
Gestión de fuentes
Análisis de eventos
Inteligencia geoespacial
Reportes institucionales
Administración de usuarios
Auditoría
Observabilidad técnica
Configuración del motor de riesgo
```

---

# 11. Calidad y gobierno de datos

Evalúa la confiabilidad de los datos procesados.

Diseña mecanismos para:

* Normalización.
* Detección de duplicados.
* Clasificación de fuentes.
* Reputación de fuentes.
* Detección de desinformación.
* Detección de contenido reciclado.
* Registro de procedencia.
* Control de versiones.
* Etiquetado manual.
* Validación humana.
* Revisión por analistas.
* Corrección de eventos.
* Fusión y separación de eventos.
* Eliminación lógica.
* Retención.
* Anonimización.
* Seudonimización.
* Minimización de datos.
* Clasificación de información.
* Catálogo de datos.
* Diccionario de datos.
* Linaje de datos.

Añade campos recomendados cuando sea necesario:

```text
source_type
source_reliability
source_category
verification_status
confidence_score
content_hash
language
country
region
province
district
latitude
longitude
published_at
collected_at
processed_at
retention_policy
classification_level
```

---

# 12. Motor de riesgo

Analiza profundamente el motor de puntuación.

Verifica:

* Cómo se calculan las señales.
* Si los pesos suman correctamente.
* Si las señales están normalizadas.
* Si existe sesgo.
* Si el resultado es reproducible.
* Si los umbrales están justificados.
* Si se registran las contribuciones.
* Si se puede explicar el resultado.
* Si se versionan los pesos.
* Si se pueden configurar sin modificar código.
* Si existe validación histórica.
* Si se miden falsos positivos.
* Si se miden falsos negativos.
* Si hay intervención humana.
* Si una alerta puede ser corregida.
* Si existe retroalimentación del analista.

La API debe poder devolver un resultado similar a:

```json
{
  "event_id": "uuid",
  "risk_score": 0.82,
  "risk_level": "alto",
  "confidence_score": 0.76,
  "model_version": "risk-engine-1.2.0",
  "factors": [
    {
      "name": "mentions_growth",
      "raw_value": 0.91,
      "weight": 0.20,
      "contribution": 0.182
    },
    {
      "name": "source_diversity",
      "raw_value": 0.70,
      "weight": 0.15,
      "contribution": 0.105
    }
  ],
  "explanation": "El riesgo aumentó por crecimiento acelerado de menciones y diversidad de fuentes.",
  "evaluated_at": "ISO-8601"
}
```

---

# 13. Observabilidad

Implementa o diseña una estrategia completa de observabilidad.

Debe incluir:

* Logs estructurados.
* Métricas.
* Trazas distribuidas.
* Correlation ID.
* Request ID.
* Pipeline Trace ID.
* Dashboards.
* Alertas técnicas.
* Alertas de negocio.
* Estado de consumidores Kafka.
* Kafka lag.
* Latencia de procesamiento.
* Errores por servicio.
* Uso de CPU.
* Uso de memoria.
* Espacio en disco.
* Conexiones de base de datos.
* Consultas lentas.
* Disponibilidad de endpoints.
* Tiempo de respuesta.
* Tasa de errores.
* Eventos procesados por minuto.
* Alertas generadas por minuto.
* Tiempo desde ingesta hasta visualización.

Considera:

```text
Prometheus
Grafana
OpenTelemetry
Loki
Tempo
Jaeger
Alertmanager
Sentry
```

Define indicadores como:

```text
MTTR
MTBF
RTO
RPO
p50
p95
p99
error_rate
throughput
consumer_lag
pipeline_latency
```

---

# 14. Continuidad operativa y recuperación

Diseña:

* Estrategia de backups.
* Backups completos.
* Backups incrementales.
* Pruebas de restauración.
* Replicación.
* Recuperación de PostgreSQL.
* Recuperación de Kafka.
* Recuperación de Redis.
* Conservación de configuraciones.
* Infraestructura como código.
* Plan de recuperación ante desastres.
* Manual de contingencia.
* Procedimiento de recuperación.
* Escenarios de pérdida parcial.
* Escenarios de pérdida total.
* Operación degradada.
* Modo sin conexión.
* Reconstrucción del pipeline.
* Recuperación de eventos no procesados.

Propón valores iniciales:

```text
RPO inicial: 24 horas
RTO inicial: 8 horas

RPO piloto: 1 hora
RTO piloto: 2 horas

RPO producción crítica: 5 a 15 minutos
RTO producción crítica: 30 a 60 minutos
```

Justifica cada recomendación.

---

# 15. Pruebas

Crea una estrategia de pruebas completa.

Incluye:

* Pruebas unitarias.
* Pruebas de integración.
* Pruebas end-to-end.
* Pruebas de contratos de API.
* Pruebas de base de datos.
* Pruebas de Kafka.
* Pruebas de Redis.
* Pruebas de autenticación.
* Pruebas de autorización.
* Pruebas de seguridad.
* Pruebas de rendimiento.
* Pruebas de carga.
* Pruebas de estrés.
* Pruebas de resistencia.
* Pruebas de recuperación.
* Pruebas de caos.
* Pruebas del motor de riesgo.
* Pruebas del pipeline NLP.
* Pruebas de duplicados.
* Pruebas de idempotencia.
* Pruebas del frontend.
* Pruebas de accesibilidad.

Herramientas posibles:

```text
pytest
pytest-asyncio
httpx
testcontainers
locust
k6
JMeter
Playwright
Vitest
React Testing Library
OWASP ZAP
```

No consideres una mejora terminada sin una prueba o validación.

---

# 16. Rendimiento

Mide y analiza:

* Tiempo de inicio.
* Tiempo de respuesta de endpoints.
* Rendimiento de consultas.
* Índices faltantes.
* Uso de memoria.
* Uso de CPU.
* Latencia de Kafka.
* Tiempo de procesamiento NLP.
* Tiempo de generación de embeddings.
* Tiempo de correlación.
* Tiempo del motor de riesgo.
* Tiempo de actualización del dashboard.
* Capacidad de usuarios concurrentes.
* Capacidad de eventos por segundo.
* Capacidad de mensajes Kafka.
* Latencia de actualización en tiempo real.

Genera una línea base antes de optimizar.

Después compara resultados.

Ejemplo:

```text
Prueba:
100 usuarios concurrentes
Duración: 5 minutos

Medir:
Average Response Time
p95
p99
Throughput
Error Rate
CPU
RAM
Database Connections
Kafka Consumer Lag
```

---

# 17. Frontend institucional

Analiza el frontend para convertirlo en una herramienta profesional.

Evalúa:

* Arquitectura de componentes.
* Gestión de estado.
* Manejo de errores.
* Estados de carga.
* Accesibilidad.
* Diseño responsive.
* Rendimiento.
* Seguridad.
* Autorización por roles.
* Navegación.
* Formularios.
* Filtros.
* Visualización de mapas.
* Visualización de alertas.
* Experiencia para operadores.
* Experiencia para analistas.
* Experiencia para directivos.
* Modo oscuro.
* Pantalla de monitoreo.
* Actualización en tiempo real.
* Exportación.
* Impresión.
* Registro de acciones.

Propón tres perfiles de interfaz:

```text
Vista ejecutiva
Vista de analista
Vista de operador
```

---

# 18. Integraciones institucionales

Diseña APIs e integraciones futuras para:

* Entidades públicas.
* Sistemas de emergencias.
* Sistemas geográficos.
* Sistemas de gestión documental.
* Plataformas de notificación.
* Sistemas de identidad.
* Directorios institucionales.
* SIEM.
* Correo institucional.
* Webhooks.
* Colas de mensajería.
* Intercambio de archivos.
* Integraciones REST.
* Integraciones por eventos.

La arquitectura debe soportar:

* API versionada.
* OpenAPI.
* Autenticación por cliente.
* API keys seguras.
* OAuth2 Client Credentials.
* Cuotas.
* Rate limiting.
* Idempotency keys.
* Webhooks firmados.
* Logs de integración.
* Reintentos.
* Dead Letter Queue.
* Auditoría.

---

# 19. Cumplimiento, privacidad y uso responsable

El sistema procesará información pública, pero eso no elimina riesgos legales, éticos o de privacidad.

Debes analizar:

* Minimización de datos.
* Finalidad del tratamiento.
* Retención.
* Eliminación.
* Anonimización.
* Acceso a datos personales.
* Perfilamiento.
* Decisiones automatizadas.
* Sesgos.
* Discriminación.
* Transparencia.
* Supervisión humana.
* Evidencias.
* Rectificación.
* Auditoría.
* Uso de fuentes autorizadas.
* Términos de uso de las fuentes.
* Propiedad intelectual.
* Prohibición de vigilancia indebida.
* Protección de poblaciones vulnerables.

Verifica de manera actualizada las normas y regulaciones aplicables en Perú antes de realizar recomendaciones legales.

No afirmes cumplimiento normativo sin evidencia.

Clasifica cada recomendación como:

```text
Técnica
Organizacional
Legal
Operativa
Documental
```

---

# 20. Infraestructura como código

Propón una estrategia progresiva para:

```text
Docker Compose
Terraform
Ansible
Kubernetes
Helm
GitHub Actions o GitLab CI
```

La infraestructura debe poder reproducirse.

No deben existir configuraciones manuales no documentadas.

Incluye:

* Configuración por ambientes.
* Desarrollo.
* Pruebas.
* Staging.
* Producción.
* Gestión de secretos.
* Despliegue automatizado.
* Rollback.
* Migraciones.
* Backups.
* Observabilidad.
* Políticas de red.
* Límites de recursos.
* Autoescalamiento.

---

# 21. CI/CD y cadena de suministro

Diseña un pipeline que incluya:

```text
Lint
Type checking
Unit tests
Integration tests
Security scanning
Dependency scanning
Secret scanning
Container scanning
Build
SBOM
Image signing
Deployment to staging
Smoke tests
Approval
Deployment to production
Rollback
```

Incluye:

* Bloqueo de despliegue ante fallos críticos.
* Dependabot o equivalente.
* Renovate.
* Versionado semántico.
* Changelog.
* Tags de Git.
* Firmado de artefactos.
* Inventario de dependencias.
* SBOM.
* Imágenes Docker no ejecutadas como root.
* Imágenes mínimas.
* Versiones fijadas.

---

# 22. Plan de implementación

No intentes modificar todo de una sola vez.

Organiza las mejoras en fases.

## Fase 0 — Diagnóstico

* Inventario.
* Auditoría.
* Riesgos.
* Línea base.
* Documentación.

## Fase 1 — Estabilización

* Corrección de errores.
* Logs.
* Manejo de excepciones.
* Validaciones.
* Pruebas básicas.
* Migraciones.
* Configuración.

## Fase 2 — Seguridad básica

* Autenticación.
* Roles.
* Protección de endpoints.
* Secretos.
* CORS.
* Rate limiting.
* Auditoría.

## Fase 3 — Integridad y trazabilidad

* Hash de contenidos.
* Linaje.
* Idempotencia.
* Versionado.
* Registro de cambios.
* Explicabilidad.

## Fase 4 — Datos reales

* Conectores.
* Normalización.
* Duplicados.
* Reputación de fuentes.
* Monitoreo del pipeline.

## Fase 5 — Escalabilidad

* Múltiples consumidores.
* Kafka escalable.
* Optimización de PostgreSQL.
* Caché.
* Balanceo.
* Pruebas de carga.

## Fase 6 — Alta disponibilidad

* Réplicas.
* Failover.
* Backups.
* Recuperación.
* Infraestructura distribuida.

## Fase 7 — Puesto de comando

* Gestión de incidentes.
* Sala situacional.
* Mapas.
* Flujos de aprobación.
* Reportes.
* Notificaciones.

## Fase 8 — Piloto institucional

* Despliegue controlado.
* Usuarios reales.
* Capacitación.
* Monitoreo.
* Retroalimentación.
* Corrección.

---

# 23. Sistema de priorización

Clasifica cada hallazgo según:

## Severidad

```text
CRÍTICA
ALTA
MEDIA
BAJA
INFORMATIVA
```

## Esfuerzo

```text
BAJO
MEDIO
ALTO
MUY ALTO
```

## Prioridad

```text
P0: corregir inmediatamente
P1: siguiente iteración
P2: mejora importante
P3: mejora futura
```

Cada hallazgo debe incluir:

```text
ID
Título
Descripción
Componente afectado
Impacto
Evidencia
Severidad
Probabilidad
Esfuerzo
Prioridad
Recomendación
Archivos relacionados
Prueba necesaria
Estado
```

---

# 24. Entregables obligatorios

Crea una carpeta:

```text
docs/audit/
```

Dentro genera los siguientes archivos:

```text
docs/audit/00_EXECUTIVE_SUMMARY.md
docs/audit/01_PROJECT_INVENTORY.md
docs/audit/02_CURRENT_ARCHITECTURE.md
docs/audit/03_SECURITY_AUDIT.md
docs/audit/04_AVAILABILITY_AUDIT.md
docs/audit/05_INTEGRITY_AUDIT.md
docs/audit/06_CONFIDENTIALITY_AUDIT.md
docs/audit/07_SCALABILITY_PLAN.md
docs/audit/08_DATA_GOVERNANCE.md
docs/audit/09_RISK_ENGINE_REVIEW.md
docs/audit/10_OBSERVABILITY_PLAN.md
docs/audit/11_BACKUP_AND_DR_PLAN.md
docs/audit/12_TESTING_STRATEGY.md
docs/audit/13_DEVSECOPS_PLAN.md
docs/audit/14_COMMAND_CENTER_ROADMAP.md
docs/audit/15_INSTITUTIONAL_READINESS.md
docs/audit/16_TECHNICAL_DEBT.md
docs/audit/17_RISK_REGISTER.md
docs/audit/18_IMPLEMENTATION_ROADMAP.md
docs/audit/19_CHANGES_APPLIED.md
docs/audit/20_PENDING_WORK.md
```

---

# 25. Informe ejecutivo

El archivo `00_EXECUTIVE_SUMMARY.md` debe explicar de forma comprensible para personas no técnicas:

* Qué es OSINT Intel.
* Estado actual.
* Nivel de madurez.
* Riesgos principales.
* Fortalezas.
* Debilidades.
* Qué falta para un piloto.
* Qué falta para producción.
* Qué falta para uso estatal.
* Costos y complejidad aproximados por fase.
* Tiempo relativo de implementación.
* Recomendaciones prioritarias.
* Decisión sugerida.

Usa una evaluación similar a:

```text
Prototipo
MVP
Piloto
Preproducción
Producción
Sistema crítico
```

No clasifiques el proyecto como producción o sistema crítico sin evidencia.

---

# 26. Registro de cambios

El archivo `19_CHANGES_APPLIED.md` debe registrar:

```text
Fecha
Archivo modificado
Tipo de cambio
Descripción
Motivo
Riesgo mitigado
Prueba ejecutada
Resultado
Posible impacto
Reversión
```

Ejemplo:

```markdown
## backend/app/core/config.py

- Tipo: seguridad.
- Cambio: validación estricta de variables de entorno.
- Motivo: evitar que el sistema inicie con credenciales vacías.
- Prueba: pytest tests/unit/test_config.py.
- Resultado: aprobado.
- Reversión: restaurar el archivo desde Git.
```

---

# 27. Informe final de ejecución

Al finalizar cada sesión, genera o actualiza:

```text
AI_WORK_REPORT.md
```

Debe contener:

```markdown
# Informe de trabajo de la IA

## Fecha y hora

## Objetivo de la sesión

## Estado inicial

## Análisis realizado

## Hallazgos

## Archivos revisados

## Archivos modificados

## Archivos creados

## Comandos ejecutados

## Pruebas realizadas

## Resultados

## Vulnerabilidades encontradas

## Vulnerabilidades corregidas

## Cambios en arquitectura

## Cambios en infraestructura

## Cambios en base de datos

## Cambios en backend

## Cambios en frontend

## Riesgos pendientes

## Errores no resueltos

## Limitaciones

## Recomendaciones

## Próximos pasos

## Comandos para continuar
```

---

# 28. Modo de implementación

Trabaja en ciclos pequeños.

Para cada ciclo:

1. Explica el problema.
2. Muestra la evidencia.
3. Propón una solución.
4. Identifica archivos afectados.
5. Evalúa riesgos.
6. Realiza el cambio.
7. Ejecuta pruebas.
8. Documenta el resultado.
9. Realiza un commit.

Usa commits pequeños y descriptivos:

```bash
git add .
git commit -m "security: validate environment configuration"
```

Tipos de commit recomendados:

```text
feat
fix
security
refactor
test
docs
perf
infra
ci
chore
```

---

# 29. Condiciones de seguridad

No debes:

* Atacar sistemas externos.
* Escanear objetivos sin autorización.
* Extraer credenciales.
* Desactivar controles de seguridad.
* Exponer secretos.
* Ejecutar comandos destructivos.
* Eliminar bases de datos.
* Borrar volúmenes sin respaldo.
* Alterar producción.
* Inventar evidencias.
* Marcar pruebas como aprobadas sin ejecutarlas.
* Introducir puertas traseras.
* Añadir telemetría oculta.
* Descargar dependencias no confiables.
* Ejecutar scripts desconocidos sin inspección.
* recopilar información personal innecesaria.

Solicita confirmación antes de:

```text
Eliminar datos
Cambiar esquemas de producción
Rotar secretos
Modificar puertos públicos
Cambiar autenticación
Ejecutar migraciones destructivas
Cambiar infraestructura crítica
```

---

# 30. Resultado esperado

Al terminar, el proyecto debe contar con:

* Diagnóstico técnico real.
* Matriz de riesgos.
* Arquitectura actual documentada.
* Arquitectura futura documentada.
* Plan de seguridad.
* Plan de disponibilidad.
* Plan de integridad.
* Plan de confidencialidad.
* Plan de escalabilidad.
* Plan de continuidad.
* Plan de observabilidad.
* Plan de pruebas.
* Plan DevSecOps.
* Hoja de ruta para puesto de comando.
* Recomendaciones de preparación institucional.
* Cambios pequeños y comprobables.
* Registro completo de modificaciones.
* Instrucciones para continuar.

---

# 31. Instrucción de inicio

Comienza ahora con el siguiente procedimiento:

1. Ejecuta `pwd`.
2. Ejecuta `git status`.
3. Lista la estructura del proyecto.
4. Identifica los archivos de documentación.
5. Lee el README.
6. Lee los archivos Docker.
7. Revisa las dependencias.
8. Revisa las variables de entorno sin mostrar secretos.
9. Ejecuta las pruebas existentes.
10. Intenta iniciar el entorno de forma segura.
11. Genera el inventario técnico.
12. Crea el registro inicial de riesgos.
13. Genera los documentos de auditoría.
14. No implementes cambios grandes hasta completar el diagnóstico.
15. Inicia por los problemas de prioridad P0 y P1.
16. Después de cada cambio, ejecuta pruebas y actualiza `AI_WORK_REPORT.md`.

Tu primera respuesta debe contener:

```text
1. Estado detectado del repositorio.
2. Arquitectura identificada.
3. Riesgos críticos iniciales.
4. Archivos que deben revisarse primero.
5. Herramientas de auditoría disponibles.
6. Plan de trabajo por fases.
7. Primer conjunto de comandos seguros que ejecutarás.
```
