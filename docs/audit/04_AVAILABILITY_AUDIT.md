# Auditoría de Disponibilidad — OSINT Intel

| Campo | Valor |
|-------|-------|
| **Alcance** | Infraestructura, servicios, datos, recuperación ante desastres |
| **Modelo de despliegue** | Single-node, Docker Compose |
| **Fecha** | Julio 2026 |

---

## 1. Resumen ejecutivo

| Métrica | Valor actual | Meta producción | Estado |
|---------|-------------|-----------------|--------|
| Uptime estimado | 95-99% | 99.9%+ | ⚠️ Insuficiente |
| RTO (Recovery Time Objective) | Horas (manual) | < 30 minutos | ⚠️ Insuficiente |
| RPO (Recovery Point Objective) | Hasta 15 min o último backup | < 5 minutos | ⚠️ Insuficiente |
| Redundancia | Ninguna | Multi-node + replicas | ❌ No implementada |
| Failover automático | No | Sí | ❌ No implementada |
| Health checks | Implementados | Implementados | ✅ Listo |
| Backup automatizado | Scripts existentes | Cron automatizado | ⚠️ Parcial |

---

## 2. Arquitectura de disponibilidad actual

```
┌─────────────────────────────────────────────────────┐
│                SINGLE NODE (Docker Compose)          │
│                                                      │
│  ┌──────────────┐  ┌──────────────┐                │
│  │   FastAPI    │  │  React 19    │                │
│  │   Backend    │  │  (estático)  │                │
│  └──────┬───────┘  └──────────────┘                │
│         │                                            │
│  ┌──────▼───────┐  ┌──────────────┐  ┌──────────┐ │
│  │ PostgreSQL 15│  │   Redis 7    │  │  Kafka   │ │
│  │  (volume)    │  │  (memory/    │  │  7.5     │ │
│  │              │  │   volume)    │  │ (broker) │ │
│  └──────────────┘  └──────────────┘  └──────────┘ │
│                                                      │
│  PUNTO ÚNICO DE FALLO: Este servidor completo       │
└─────────────────────────────────────────────────────┘
```

**Problema fundamental:** Todos los componentes residen en un solo servidor. Un fallo de hardware, OS, o red deja la plataforma completamente fuera de servicio.

---

## 3. Análisis por componente

### 3.1 PostgreSQL 15

| Parámetro | Valor actual | Meta producción |
|-----------|-------------|-----------------|
| Instancias | 1 | 1 primaria + 1+ replicas |
| Replicación | Ninguna | Streaming WAL (síncrona o asincrónica) |
| Backups | `pg_dump` manual/script | Automático + WAL archiving + point-in-time recovery |
| Encriptación en reposo | No verificado | TDE o filesystem encryption |
| Encriptación en tránsito | Configurable (sslmode) | Obligatorio |
| Connection pooling | SQLAlchemy (10+20) | PgBouncer o similar |
| Failover | Manual | Patroni / repmgr / managed service |

**Riesgo:** Pérdida total de datos si el disco falla sin backups recientes.

### 3.2 Redis 7

| Parámetro | Valor actual | Meta producción |
|-----------|-------------|-----------------|
| Instancias | 1 | Redis Sentinel (3) o Redis Cluster |
| Persistencia | Configurable (RDB/AOF) | AOF con fsync cada segundo |
| Memoria | Limitada por host | Maxmemory policy configurada |
| Failover | Ninguno (fallback a in-memory en app) | Sentinel automático |
| Datos en Redis | Rate limiting, cache | No críticos (la app sobrevive sin Redis) |

**Riesgo:** Bajo — el sistema degradado con fallback in-memory mantiene funcionalidad básica. Pérdida de contadores de rate limiting al reiniciar.

### 3.3 Apache Kafka 7.5

| Parámetro | Valor actual | Meta producción |
|-----------|-------------|-----------------|
| Brokers | 1 | 3+ (replication factor ≥ 2) |
| Partitions | Configuradas | Configuradas con repartición |
| Replication | Ninguna | Replication factor ≥ 2 |
| Consumers | 4 (NLP, Event, Risk, Anomaly) | 4+ con group management |
| Retención | Configurable | Configurable (7-30 días) |
| Persistencia | En disco | Disco con buena I/O |

**Riesgo:** Alto — messages en cola se pierden si el broker falla. Los consumidores no pueden reconstruir datos perdidos. Sin replicación, no hay recuperación de Kafka internamente.

### 3.4 FastAPI Backend

| Parámetro | Valor actual | Meta producción |
|-----------|-------------|-----------------|
| Workers | 1 (uvicorn) | 2-4 (multiprocessing) |
| Health checks | Implementados | Implementados + readiness probe |
| Graceful shutdown | Configurable | Implementado |
| Load balancing | Ninguno | Nginx/HAProxy/ALB |

### 3.5 React Frontend

| Parámetro | Valor actual | Meta producción |
|-----------|-------------|-----------------|
| Serving | FastAPI static files o nginx | CDN + nginx |
| Build | Vite | Vite + cache busting |
| Compresión | Verificar | gzip/brotli |

---

## 4. Health checks — Detalle

### 4.1 Endpoints implementados

```python
# GET /health/live
# → 200 OK si el proceso está activo
# → Uso: Liveness probe (Kubernetes/Docker)

# GET /health/ready
# → 200 OK si DB + Redis + Kafka están conectados
# → 503 si alguno falla
# → Uso: Readiness probe

# GET /health
# → Respuesta detallada con:
#   - database: connected/disconnected, pool status
#   - redis: connected/disconnected, fallback status
#   - kafka: connected/disconnected, broker info
#   - uptime: seconds since start
#   - version: app version
```

### 4.2 Integración con orquestadores

| Orquestador | Liveness | Readiness | Estado |
|-------------|----------|-----------|--------|
| Docker Compose | `healthcheck` manual | No nativo | Configurable |
| Kubernetes | `livenessProbe` | `readinessProbe` | Requiere migración |
| Docker Swarm | `healthcheck` | `healthcheck` | Configurable |

---

## 5. Pool de conexiones

### 5.1 SQLAlchemy — PostgreSQL

```python
# core/database.py
engine = create_engine(
    DATABASE_URL,
    pool_size=10,           # Conexiones permanentes en el pool
    max_overflow=20,        # Conexiones adicionales bajo demanda
    pool_pre_ping=True,     # Verifica conexión antes de usar
    pool_recycle=3600,      # Recicla conexiones después de 1 hora
)
```

| Métrica | Valor | Impacto |
|---------|-------|---------|
| pool_size | 10 | Maneja 10 queries concurrentes sin crear nuevas conexiones |
| max_overflow | 20 | Hasta 30 conexiones totales bajo carga pico |
| pool_pre_ping | True | Detecta conexiones muertas y las reemplaza |
| pool_recycle | 3600 | Previene timeouts de PostgreSQL (default: 8h) |

**Análisis:** El pool es adecuado para un entorno piloto con 5-20 usuarios concurrentes. Para producción con más carga, considerar PgBouncer como pooler externo.

### 5.2 Redis — Timeouts

```python
# core/redis_cache.py
redis_client = Redis(
    socket_timeout=5,        # Timeout de operación: 5s
    socket_connect_timeout=3, # Timeout de conexión: 3s
    retry_on_timeout=True,   # Reintentar una vez
)
```

**Fallback:** Si Redis no responde, el sistema opera con diccionario in-memory (rate limiting y cache degradados pero funcionales).

---

## 6. Pipeline de procesamiento — Disponibilidad

### 6.1 Cadena de dependencias

```
Ingestion Service → Kafka(raw_items) → NLP Consumer → Kafka(nlp_results) → Event Consumer → Kafka(event_results) → Risk Consumer → Kafka(risk_results) → Anomaly Consumer
```

| Punto de fallo | Impacto | Recuperación |
|----------------|---------|--------------|
| Ingestion Service cae | No se ingieren nuevos datos | Reinicio manual; datos anteriores intactos |
| Kafka cae | Pipeline completo se detiene | Reinicio del broker; consumidores reconectan |
| NLP Consumer cae | raw_items se acumulan en Kafka | Reinicio del consumer; procesa backlog |
| Event Consumer cae | nlp_results se acumulan | Reinicio del consumer; procesa backlog |
| Risk Consumer cae | event_results se acumulan | Reinicio del consumer; procesa backlog |
| Anomaly Consumer cae | risk_results se acumulan, no se generan alertas | Reinicio del consumer |

**Fortaleza:** Kafka actúa como buffer. Los consumidores pueden reconectarse y procesar el backlog. No se pierden datos mientras Kafka esté vivo.

**Debilidad:** Si Kafka cae y no hay replicación, los mensajes en cola se pierden.

### 6.2 Ingestión de datos

| Parámetro | Valor | Configurable |
|-----------|-------|-------------|
| Intervalo | 15 minutos (default) | Sí, via `INGESTION_INTERVAL_MINUTES` |
| Puede deshabilitarse | Sí | `INGESTION_ENABLED=false` |
| Fuentes | RSS, APIs, carga manual | Configurable |

---

## 7. Estrategia de backup

### 7.1 Scripts disponibles

| Script | Descripción | Comando |
|--------|-------------|---------|
| `backup.sh` | Backup completo de PostgreSQL | `pg_dump` con timestamp |
| `restore.sh` | Restauración desde backup | `pg_restore` o `psql` |

### 7.2 Ejemplo de uso

```bash
# Backup
./scripts/backup.sh
# → Genera: backups/osint_intel_YYYYMMDD_HHMMSS.sql.gz

# Restore
./scripts/restore.sh backups/osint_intel_20260715_143000.sql.gz
# → Restaura la base de datos completa
```

### 7.3 Gaps en backup

| Aspecto | Estado actual | Recomendación |
|---------|--------------|---------------|
| Automatización | Manual (scripts existentes) | Cron job diario mínimo |
| Retención | No configurada | Política de 30 días con rotación |
| Encriptación | No implementada | `pg_dump --cipher-algo=aes256` |
| Almacenamiento off-site | No | Copia a S3, GCS, o storage remoto |
| Verificación | No | Ejecutar restore en ambiente de testing periódicamente |
| WAL archiving | No | Para point-in-time recovery |
| Backup de Redis | No | RDB snapshot (si datos en Redis son críticos) |
| Backup de Kafka | No | Snapshot de topics (si Messages son críticos) |

---

## 8. Ejercicio de Disaster Recovery (DR)

### 8.1 Estado actual

| Actividad | Estado | Notas |
|-----------|--------|-------|
| Exercise de DR formal | ❌ No ejecutado | Nunca se ha probado la recuperación |
| Documentación de DR | ❌ No existe | No hay runbook de recuperación |
| RTO medido | ❌ Desconocido | No se ha cronometrado una recuperación |
| RPO medido | ❌ Desconocido | No se ha validado cuántos datos se perderían |
| Backup probado | ❌ No verificado | No se ha confirmado que los backups son restaurables |

### 8.2 Procedure de DR propuesta (runbook básico)

```
ESCENARIO: Servidor principal caído (fallo de hardware/OS)

PASO 1 — DETECCIÓN (0-5 min)
  □ Verificar que el servidor no responde
  □ Confirmar que no es un problema de red local
  □ Notificar al equipo de operaciones

PASO 2 — ASIGNACIÓN DE NUEVO SERVIDOR (5-30 min)
  □ Provisionar nuevo servidor (si cloud: < 5 min)
  □ Instalar Docker y Docker Compose
  □ Clonar repositorio o copiar artifacts

PASO 3 — RESTAURACIÓN DE DATOS (30-90 min)
  □ Copiar último backup de PostgreSQL al nuevo servidor
  □ Restaurar: ./scripts/restore.sh <backup_file>
  □ Verificar integridad de datos:
    - Contar registros en tablas principales
    - Verificar últimos eventos
    - Confirmar que users existen

PASO 4 — RESTAURACIÓN DE SERVICIOS (90-120 min)
  □ Levantar servicios: docker-compose up -d
  □ Verificar health checks:
    - GET /health/live → 200
    - GET /health/ready → 200
    - GET /health → todo OK
  □ Verificar autenticación con usuario admin
  □ Verificar que el pipeline de Kafka se reconecta

PASO 5 — VERIFICACIÓN (120-150 min)
  □ Login con credenciales de prueba
  □ Consultar dashboard
  □ Verificar que eventos recientes aparecen
  □ Confirmar que la ingestion funciona
  □ Notificar a usuarios que el sistema está operativo

TIEMPO TOTAL ESTIMADO: 2.5 - 4 horas (primera vez)
                        1 - 2 horas (con práctica)
```

---

## 9. Métricas de disponibilidad

### 9.1 Estimación actual

| Componente | Uptime estimado | MTBF | MTTR |
|------------|----------------|------|------|
| PostgreSQL | 99% (single node) | ~720 horas | 1-4 horas |
| Redis | 99% (con fallback) | ~720 horas | 30 min - 1 hora |
| Kafka | 98% (single broker) | ~360 horas | 1-2 horas |
| FastAPI | 99% | ~720 horas | 15-30 min |
| **Sistema completo** | **95-99%** | — | **2-4 horas** |

### 9.2 Impacto de indisponibilidad

| Duración | Impacto |
|----------|---------|
| < 5 minutos | Molestia menor, pipeline acumula backlog |
| 5-30 minutos | Pérdida de datos de ingestion en curso, alertas retardadas |
| 30 min - 2 horas | Significativo, usuarios no pueden operar |
| 2-8 horas | Crítico, pérdida de datos potencial (si Kafka cae) |
| > 8 horas | Catastrófico sin backup reciente |

---

## 10. Recomendaciones por fase

### 10.1 Fase: Piloto controlado (2-4 semanas)

| # | Acción | Esfuerzo | Impacto |
|---|--------|----------|---------|
| 1 | Ejecutar exercise de DR y documentar RTO/RPO real | Bajo | Validar capacidad de recuperación |
| 2 | Automatizar backups con cron (diario) | Bajo | Asegurar backups regulares |
| 3 | Configurar retención de backups (30 días) | Bajo | Evitar acumulación de archivos |
| 4 | Agregar health check a Docker Compose | Bajo | Detección automática de fallos |
| 5 | Documentar procedure de escalation | Bajo | Respuesta consistente ante incidentes |

### 10.2 Fase: Producción (3-6 meses)

| # | Acción | Esfuerzo | Impacto |
|---|--------|----------|---------|
| 1 | Desplegar PostgreSQL con streaming replication (1 primaria + 1 replica) | Medio | Eliminar SPOF de base de datos |
| 2 | Implementar Redis Sentinel (3 nodos) | Medio | Failover automático de Redis |
| 3 | Escalar Kafka a 3 brokers con replication factor 2 | Medio-Alto | Proteger contra pérdida de messages |
| 4 | Load balancer (nginx/HAProxy/ALB) | Medio | Distribuir tráfico, health checking |
| 5 | WAL archiving + point-in-time recovery | Medio | RPO < 1 minuto para PostgreSQL |
| 6 | Backup encriptado + almacenamiento off-site | Bajo | Protección contra ransomware/fallo físico |
| 7 | Monitoreo externo con alertas | Medio | Detección proactiva de incidentes |
| 8 | CDN para frontend estático | Bajo | Mejor performance y disponibilidad |

### 10.3 Fase: Uso estatal / misión crítica (6-12 meses)

| # | Acción | Esfuerzo | Impacto |
|---|--------|----------|---------|
| 1 | Multi-AZ o multi-region deployment | Alto | Resiliencia geográfica |
| 2 | Managed database (RDS, Cloud SQL, Azure SQL) | Medio | HA nativa, backups automáticos |
| 3 | BCP formal con ejercicios trimestrales | Medio | Cumplimiento normativo |
| 4 | SLA 99.95%+ con monitoreo 24/7 | Alto | Garantía de servicio |
| 5 | Chaos engineering controlado | Alto | Validar resiliencia bajo fallos |

---

## 11. Costos estimados de HA por fase

| Fase | Infraestructura | Desarrollo | Total estimado |
|------|----------------|------------|----------------|
| Piloto | $50-100/mes | $500-1,000 | $500-1,100 |
| Producción | $300-800/mes | $5,000-15,000 | $5,300-15,800 |
| Estatal | $1,000-3,000/mes | $20,000-50,000 | $21,000-53,000 |

> **Nota:** Costos de infraestructura son recurrentes. Costos de desarrollo son una vez para implementar HA.

---

## 12. Resumen y decisión

### Estado actual de disponibilidad

```
                    Actual          Meta Piloto     Meta Producción    Meta Estatal
Uptime              95-99%          99%             99.9%              99.95%
RTO                 2-4 horas       2-4 horas       < 30 minutos       < 15 minutos
RPO                 15 min - 24h    24 horas        < 5 minutos        < 1 minuto
Redundancia         Ninguna         Básica          Multi-node         Multi-AZ/region
Failover            Manual          Manual          Automático         Automático
Backup              Manual          Automático      Automático+offsite Automático+encriptado
Monitoreo           Health checks   Health checks   Externo+alertas    24/7
```

### Decisión recomendada

> **El sistema actual es adecuado para piloto controlado con equipos técnicos internos que puedan ejecutar recovery manual. No es adecuado para producción ni uso estatal sin las mejoras listadas en las fases 10.2 y 10.3.**

**Prioridad absoluta antes de piloto:** Ejecutar el exercise de DR (Acción 1, Fase 10.1). Este ejercicio validará si los backups funcionan, cuánto tiempo toma la recuperación, y qué gaps adicionales existen en el proceso. Es de bajo esfuerzo y alto impacto.
