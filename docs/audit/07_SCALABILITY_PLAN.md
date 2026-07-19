# Plan de Escalabilidad — OSINT Intel

**Fecha:** 2026-07-19
**Versión del sistema:** OSINT Intel v1.0
**Alcance:** Capacidad, rendimiento, escalabilidad horizontal y vertical
**Clasificación:** CONFIDENCIAL — Uso interno

---

## 1. Resumen Ejecutivo

Este documento define la estrategia de escalabilidad de OSINT Intel desde la arquitectura actual (piloto, nodo único) hasta una arquitectura de alta disponibilidad apta para producción estatal. Se analizan cuellos de botella, se definen fases de escalamiento y se establecen métricas de decisión para cada transición.

| Parámetro | Estado Actual | Estado Objetivo (Producción) |
|---|---|---|
| Infraestructura | Docker Compose, nodo único | Kubernetes, multi-nodo |
| FastAPI | 1 instancia | 3+ instancias (stateless) |
| PostgreSQL | 1 instancia, pooling 10+20 | Managed / Streaming Replication |
| Redis | 1 instancia | Cluster Redis o managed |
| Kafka | 1 broker | 3+ brokers, ISR replication |
| Frontend | Build estático | CDN global |
| NLP (spaCy) | CPU single-core | GPU multi-instance |

---

## 2. Arquitectura Actual

### 2.1 Stack Tecnológico

```
┌──────────────────────────────────────────────────────┐
│                    Docker Compose                      │
│                                                       │
│  ┌──────────┐  ┌──────────┐  ┌───────────────────┐  │
│  │ React 19 │  │ FastAPI  │  │ PostgreSQL 15     │  │
│  │ (nginx)  │  │ (uvicorn)│  │ (pgvector)        │  │
│  │ :3000    │  │ :8000    │  │ :5432             │  │
│  └──────────┘  └────┬─────┘  └───────────────────┘  │
│                     │                                 │
│  ┌──────────┐  ┌────┴─────┐  ┌───────────────────┐  │
│  │ Redis 7  │  │ Kafka    │  │ spaCy +           │  │
│  │ :6379    │  │ 7.5      │  │ sentence-transform│  │
│  └──────────┘  │ :9092    │  │ :8001 (NLP svc)  │  │
│                └──────────┘  └───────────────────┘  │
└──────────────────────────────────────────────────────┘
```

### 2.2 Recursos Actuales

| Componente | CPU | Memoria | Disco | Conexiones |
|---|---|---|---|---|
| FastAPI | 2 vCPU | 512 MB | - | pooling: 10+20 |
| PostgreSQL | 2 vCPU | 2 GB | 50 GB SSD | max_connections: 30 |
| Redis | 1 vCPU | 256 MB | - | - |
| Kafka | 2 vCPU | 1 GB | 20 GB | 1 broker |
| NLP Service | 2 vCPU | 2 GB | 5 GB | - |
| React (nginx) | 0.5 vCPU | 128 MB | - | - |

### 2.3 Capacidad Actual Estimada

| Métrica | Capacidad Estimada |
|---|---|
| Eventos procesados/segundo | ~50 (NLP-bound) |
| Consultas API/segundo | ~200 (con pooling) |
| Usuarios concurrentes | ~50 |
| Datos almacenados | ~10 GB |
| Latencia P95 API | <200ms |
| Latencia P95 NLP | <2s |

---

## 3. Análisis de Cuellos de Botella

### 3.1 Cuellos de Botella Identificados

| # | Componente | Tipo | Severidad | Descripción |
|---|---|---|---|---|
| B-001 | NLP Pipeline | CPU-bound | **Crítico** | spaCy + sentence-transformers consumen CPU intensivamente |
| B-002 | Kafka broker único | Infraestructura | **Alto** | Sin tolerancia a fallos, sin paralelismo de consumo |
| B-003 | PostgreSQL single-node | Infraestructura | **Alto** | Sin replicación, sin failover automático |
| B-004 | Redis single-node | Infraestructura | **Alto** | Sin clustering, pérdida = cache miss masivo |
| B-005 | Connection pooling (10+20) | Configuración | **Medio** | Límite para alta concurrencia |
| B-006 | Sync processing en ingestion | Código | **Medio** | Bloqueo durante procesamiento NLP |

### 3.2 Análisis por Componente

#### B-001: NLP Pipeline (CPU-bound)

```
Ingestión → [CPU: tokenización spaCy] → [CPU: sentence-transformers] → [CPU: embeddings] → Eventos
                                   ↑                                    ↑
                              400ms avg                          800ms avg
```

- **Causa raíz:** sentence-transformers ejecuta inferencia en CPU (sin GPU).
- **Impacto:** Throughput máximo ~50 eventos/segundo.
- **Escala:** Cada instancia NLP agrega ~50 eventos/segundo linealmente.

#### B-002: Kafka Broker Único

- **Causa raíz:** Un solo broker no distribuye carga ni tolera fallos.
- **Impacto:** Pérdida del broker = pipeline completo detenido.
- **Escala:** 3 brokers permiten ISR replication y distribución de particiones.

#### B-003: PostgreSQL Single-Node

- **Causa raíz:** Sin replicación, sin streaming replication.
- **Impacto:** Pérdida del nodo = pérdida de datos no respaldados.
- **Escala:** Streaming replication con 1+ replicas para read scaling.

### 3.3 Análisis de Escalabilidad por Tipo

| Tipo | Componente Actual | Estrategia |
|---|---|---|
| **Stateless** | FastAPI | Horizontal scaling (más instancias) |
| **Stateful** | PostgreSQL | Vertical → Streaming Replication → Managed |
| **Stateful** | Redis | Vertical → Cluster → Managed |
| **Stateful** | Kafka | Multi-broker → Managed |
| **CPU-bound** | NLP | GPU instances → Horizontal |

---

## 4. Estrategia de Escalabilidad por Fases

### Fase 0: Piloto (Actual)

**Estado:** Docker Compose, nodo único
**Capacidad:** ~50 usuarios concurrentes, ~10 GB datos

| Componente | Configuración |
|---|---|
| FastAPI | 1 instancia, uvicorn workers=4 |
| PostgreSQL | 1 instancia, pooling 10+20 |
| Redis | 1 instancia |
| Kafka | 1 broker |
| NLP | 1 instancia CPU |

**Adecuado para:**
- Pruebas internas
- Validación de funcionalidad
- Demostraciones a stakeholders
- Hasta 10 usuarios operacionales

---

### Fase 1: Pre-Producción

**Objetivo:** Soportar 100-500 usuarios concurrentes
**Timeline estimado:** 0-3 meses

| Componente | Cambio | Rationale |
|---|---|---|
| FastAPI | 2-3 instancias | Stateless, escala linealmente |
| PostgreSQL | Vertical a 4 vCPU, 8 GB RAM | Más conexiones, más cache |
| PostgreSQL | Connection pooling: 20+40 | Duplicar capacidad de conexiones |
| Redis | Vertical a 2 vCPU, 1 GB | Más operaciones/segundo |
| Kafka | 2 brokers | Tolerancia a fallos básica |
| NLP | 2 instancias | Duplicar throughput NLP |
| Load Balancer | nginx/HAProxy | Distribuir tráfico entre instancias |

#### Arquitectura Fase 1

```
                    ┌─────────────────┐
                    │  Load Balancer  │
                    │  (nginx/HAProxy)│
                    └────────┬────────┘
                             │
              ┌──────────────┼──────────────┐
              │              │              │
        ┌─────┴─────┐ ┌─────┴─────┐ ┌─────┴─────┐
        │ FastAPI   │ │ FastAPI   │ │ FastAPI   │
        │ Inst. 1   │ │ Inst. 2   │ │ Inst. 3   │
        └─────┬─────┘ └─────┬─────┘ └─────┬─────┘
              │              │              │
              └──────┬───────┴──────┬───────┘
                     │              │
              ┌──────┴──────┐ ┌─────┴──────┐
              │ PostgreSQL  │ │ Redis      │
              │ (master)    │ │ (standalone│
              │ 4 vCPU/8GB  │ │ 2 vCPU/1GB)│
              └─────────────┘ └────────────┘
                     │
              ┌──────┴──────┐
              │ Kafka       │
              │ 2 brokers   │
              └─────────────┘
```

**Métricas de decisión para Fase 2:**
- CPU promedio >70% sostenido por 1+ hora
- Conexiones DB >80% del máximo
- Latencia P95 API >500ms
- Usuarios concurrentes >300

---

### Fase 2: Producción

**Objetivo:** Soportar 500-5,000 usuarios concurrentes
**Timeline estimado:** 3-9 meses

| Componente | Cambio | Rationale |
|---|---|---|
| FastAPI | 5-10 instancias (Kubernetes HPA) | Auto-escalamiento por CPU/request |
| PostgreSQL | Streaming Replication (1 master + 2 replicas) | Read scaling, failover |
| PostgreSQL | Connection pooling: 30+60 | Alta concurrencia |
| Redis | Redis Sentinel (3 nodos) | Failover automático |
| Kafka | 3 brokers, ISR=3 | Tolerancia a fallos completa |
| NLP | 3-5 instancias con GPU | Aceleración de inferencia |
| Frontend | CDN (CloudFront/Cloudflare) | Distribución estática global |
| Monitoring | Prometheus + Grafana | Observabilidad completa |

#### Arquitectura Fase 2

```
                    ┌──────────────────┐
                    │  CDN (CloudFront)│
                    └────────┬─────────┘
                             │
                    ┌────────┴─────────┐
                    │  Load Balancer   │
                    │  (L7 / ALB)      │
                    └────────┬─────────┘
                             │
              ┌──────────────┼──────────────┐
              │              │              │
         ┌────┴────┐   ┌────┴────┐   ┌────┴────┐
         │ K8s Pod │   │ K8s Pod │   │ K8s Pod │  ← HPA: 5-10 pods
         │ FastAPI │   │ FastAPI │   │ FastAPI │
         └────┬────┘   └────┬────┘   └────┬────┘
              │              │              │
              └──────┬───────┴──────┬───────┘
                     │              │
              ┌──────┴──────┐ ┌────┴─────┐
              │ PostgreSQL  │ │ Redis    │
              │ Master      │ │ Sentinel │
              │ + 2 Replicas│ │ 3 nodos  │
              └─────────────┘ └──────────┘
                     │
              ┌──────┴──────┐
              │ Kafka       │
              │ 3 brokers   │
              │ ISR=3       │
              └─────────────┘
                     │
              ┌──────┴──────┐
              │ NLP Pods    │
              │ 3-5 GPU     │
              └─────────────┘
```

**Métricas de decisión para Fase 3:**
- Usuarios concurrentes >3,000
- Datos >100 GB
- Requisito de HA (<1 min downtime)
- Presencia multi-region

---

### Fase 3: Alta Disponibilidad / Multi-Región

**Objetivo:** Soportar 5,000+ usuarios, geo-redundancia, disaster recovery
**Timeline estimado:** 9-18 meses

| Componente | Cambio | Rationale |
|---|---|---|
| FastAPI | Multi-AZ deployment | Disponibilidad zona |
| PostgreSQL | Managed (RDS/Cloud SQL) + cross-region read replica | Geo-redundancia |
| Redis | Managed (ElastiCache) + cross-region | Geo-redundancia |
| Kafka | Managed (MSK/Confluent) multi-AZ | Disponibilidad zona |
| NLP | GPU instances multi-AZ | Redundancia de procesamiento |
| Backup | Cross-region automated | Disaster recovery |
| DNS | Route53 con failover | Routing geográfico |

#### Arquitectura Fase 3

```
┌──────────────────────────────────────────────────────────────────┐
│                        REGIÓN PRINCIPAL                           │
│  ┌──────────────────────────────────────────────────────────┐    │
│  │  K8s Cluster (EKS/GKE)                                   │    │
│  │  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐       │    │
│  │  │FastAPI  │ │FastAPI  │ │FastAPI  │ │NLP Pods │       │    │
│  │  │(HPA)    │ │(HPA)    │ │(HPA)    │ │(GPU)    │       │    │
│  │  └─────────┘ └─────────┘ └─────────┘ └─────────┘       │    │
│  └──────────────────────────────────────────────────────────┘    │
│                                                                   │
│  ┌─────────────────┐  ┌─────────────┐  ┌─────────────────┐     │
│  │ PostgreSQL RDS  │  │ ElastiCache │  │ MSK (3 brokers) │     │
│  │ Multi-AZ        │  │ Redis       │  │ Multi-AZ        │     │
│  └─────────────────┘  └─────────────┘  └─────────────────┘     │
└──────────────────────────────────────────────────────────────────┘
                              │
                    Cross-Region Replication
                              │
┌──────────────────────────────────────────────────────────────────┐
│                        REGIÓN SECUNDARIA                          │
│  ┌─────────────────┐  ┌─────────────┐  ┌─────────────────┐     │
│  │ PostgreSQL RDS  │  │ ElastiCache │  │ MSK (1 broker)  │     │
│  │ Read Replica    │  │ Read Replica│  │ Standby         │     │
│  └─────────────────┘  └─────────────┘  └─────────────────┘     │
│                                                                   │
│  ┌──────────────────────────────────────────────────────────┐    │
│  │  K8s Cluster (reduced) — Failover only                   │    │
│  │  ┌─────────┐ ┌─────────┐                                 │    │
│  │  │FastAPI  │ │NLP Pods │                                 │    │
│  │  │(2 pods) │ │(1 GPU)  │                                 │    │
│  │  └─────────┘ └─────────┘                                 │    │
│  └──────────────────────────────────────────────────────────┘    │
└──────────────────────────────────────────────────────────────────┘
```

---

## 5. Estrategia por Componente

### 5.1 FastAPI — Escalamiento Horizontal

| Propiedad | Estado |
|---|---|
| Statefulness | **Stateless** — escala linealmente |
| Método | Horizontal scaling (más instancias) |
| Load balancing | Round-robin / least-connections |
| Auto-escalado | Kubernetes HPA (CPU >70%, req/s >threshold) |
| Sesiones | Redis-backed (no en memoria) |

**Configuración de Auto-escalado (Kubernetes HPA):**

```yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: fastapi-hpa
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: fastapi
  minReplicas: 3
  maxReplicas: 15
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
  - type: Pods
    pods:
      metric:
        name: http_requests_per_second
      target:
        type: AverageValue
        averageValue: "100"
```

**Pooling de conexiones por instancia:**

| Entorno | Pool Size | Overflow | Total por Instancia |
|---|---|---|---|
| Piloto | 10 | 20 | 30 |
| Pre-Producción | 15 | 30 | 45 |
| Producción | 20 | 40 | 60 |

**Capacidad estimada por instancia:**

| Instancias | Queries/seg | Usuarios Concurrentes | Eventos/seg |
|---|---|---|---|
| 1 | ~200 | ~50 | ~50 |
| 3 | ~600 | ~150 | ~150 |
| 5 | ~1,000 | ~250 | ~250 |
| 10 | ~2,000 | ~500 | ~500 |

### 5.2 PostgreSQL — Escalamiento Vertical + Read Replicas

| Fase | Estrategia | Configuración |
|---|---|---|
| Piloto | Vertical | 2 vCPU, 2 GB, pooling 10+20 |
| Pre-Producción | Vertical | 4 vCPU, 8 GB, pooling 20+40 |
| Producción | Streaming Replication | Master + 2 replicas, pooling 30+60 |
| HA | Managed + Cross-region | RDS Multi-AZ + read replica cross-region |

**Read Replicas para escalabilidad de lectura:**

```
        ┌──────────────┐
        │   FastAPI    │
        │  (writes)    │───────┐
        └──────────────┘       │
                               ▼
                      ┌──────────────┐
                      │  PostgreSQL  │
                      │   Master     │──── Streaming Replication ──┐
                      └──────────────┘                              │
                                                                    │
                      ┌──────────────┐  ┌──────────────┐          │
                      │  Replica 1   │  │  Replica 2   │◀─────────┘
                      │  (reads)     │  │  (reads)     │
                      └──────────────┘  └──────────────┘
```

**Métricas de decisión:**

| Métrica | Umbral |
|---|---|
| CPU DB >70% sostenido | Vertical o replicación |
| Conexiones >80% máximo | Aumentar pooling o replicas |
| Latencia query >100ms P95 | Investigar índices, vertical |
| Datos >100 GB | Evaluar particionamiento |

### 5.3 Redis — Sentinel → Cluster

| Fase | Estrategia | Configuración |
|---|---|---|
| Piloto | Standalone | 1 nodo, 256 MB |
| Pre-Producción | Vertical | 1 nodo, 1 GB |
| Producción | Sentinel | 3 nodos, failover automático |
| HA | Cluster | 6+ nodos, sharding automático |

**Impacto de pérdida de Redis:**

| Función | Impacto de Pérdida | Mitigación |
|---|---|---|
| Cache de consultas | Cache miss masivo → carga en DB | Fallback a DB con retry |
| Rate limiting | Sin rate limiting temporal | Fallback a in-memory |
| Sesiones de usuario | Sesiones perdidas → re-login | Re-autenticación |
| JWT blacklist | Tokens revocados válidos | TTL corto de tokens |

**La implementación actual ya incluye fallback a in-memory para rate limiting**, lo cual es una práctica correcta. Se recomienda extender este patrón a todas las funciones de Redis.

### 5.4 Kafka — Multi-Broker

| Fase | Brokers | Particiones | ISR |
|---|---|---|---|
| Piloto | 1 | 1 por topic | 1 |
| Pre-Producción | 2 | 3 por topic | 2 |
| Producción | 3+ | 6+ por topic | 3 |

**Configuración de topics recomendada:**

```bash
# Pre-producción
kafka-topics.sh --create --topic events.raw \
  --partitions 3 --replication-factor 2 \
  --bootstrap-server kafka1:9092,kafka2:9092

# Producción
kafka-topics.sh --create --topic events.raw \
  --partitions 6 --replication-factor 3 \
  --bootstrap-server kafka1:9092,kafka2:9092,kafka3:9092
```

**Impacto de pérdida de broker único:**

| Escenario | Impacto | Recuperación |
|---|---|---|
| Broker cae temporalmente | Pipeline detenido | Restart manual |
| Broker cae con pérdida de datos | Pérdida de eventos en cola | Desde último backup |
| Broker con datos corruptos | Procesamiento incorrecto | Restaurar desde backup |

### 5.5 NLP Pipeline — CPU/GPU Scaling

| Fase | Instancias | Hardware | Throughput |
|---|---|---|---|
| Piloto | 1 | 2 vCPU, 2 GB | ~50 evt/s |
| Pre-Producción | 2 | 4 vCPU, 4 GB cada una | ~100 evt/s |
| Producción | 3-5 | GPU (T4/A10G) | ~500 evt/s |
| HA | 5+ | GPU multi-AZ | ~1,000+ evt/s |

**Optimizaciones de NLP:**

| Optimización | Impacto | Esfuerzo |
|---|---|---|
| Batch processing en sentence-transformers | +200% throughput | Bajo |
| Model caching en memoria | -50% latencia startup | Bajo |
| Quantización de modelos | -40% uso de memoria | Medio |
| GPU inference | +1000% throughput | Alto (infra) |
| Model distillation | -60% tamaño modelo | Alto (ML) |

---

## 6. Frontend — CDN y Cache

### 6.1 Estrategia de Distribución

| Fase | Estrategia | Cache |
|---|---|---|
| Piloto | nginx estático | N/A |
| Pre-Producción | CDN regional | 1 hora |
| Producción | CDN global | 24 horas + invalidación |
| HA | Multi-region CDN | Edge caching agresivo |

**Ventajas del frontend React estático:**

- Build optimizado con code splitting
- Assets estáticos cacheables agresivamente
- Sin estado servidor-side
- CDN-ready por diseño
- TTL de cache largo (cambios poco frecuentes)

**Configuración CDN recomendada:**

```
# CloudFront / Cloudflare
Cache-Control: public, max-age=31536000, immutable  # Assets con hash
Cache-Control: public, max-age=3600                  # index.html
```

---

## 7. Monitoreo y Alertas de Escalabilidad

### 7.1 Métricas Clave

| Métrica | Fuente | Umbral de Alerta | Acción |
|---|---|---|---|
| CPU uso promedio | Prometheus/node_exporter | >70% por 10 min | Escalar horizontal |
| Memoria uso | Prometheus/node_exporter | >80% | Escalar vertical o horizontal |
| DB conexiones activas | pg_stat_activity | >80% pool | Aumentar pooling/reps |
| DB queries lentas | pg_stat_statements | >100ms P95 | Optimizar índices |
| Redis hit rate | Redis INFO | <90% | Aumentar memoria Redis |
| Kafka lag consumer | Kafka consumer group | >10,000 msgs | Agregar consumers |
| API latency P95 | Prometheus/FASTAPI | >500ms | Escalar FastAPI |
| NLP queue depth | Kafka topic size | >50,000 msgs | Agregar NLP instances |
| Error rate | Prometheus | >1% | Investigar causa raíz |
| Disk usage | node_exporter | >80% | Agregar almacenamiento |

### 7.2 Dashboard de Capacidad

```
┌─────────────────────────────────────────────────────────┐
│                    CAPACITY DASHBOARD                     │
├──────────────┬──────────────┬──────────────┬────────────┤
│ FastAPI      │ PostgreSQL   │ Redis        │ Kafka      │
│ CPU: 45%     │ CPU: 32%     │ Mem: 67%     │ Lag: 234   │
│ Mem: 52%     │ Conn: 18/30  │ Hit: 97.2%   │ Brokers: 1 │
│ Inst: 1/1    │ Queries: 45/s│ Ops: 1.2k/s  │ Topics: 4  │
│ Latency: 89ms│ Slow: 2      │ Keys: 12.4k  │ Part: 4    │
└──────────────┴──────────────┴──────────────┴────────────┘
```

---

## 8. Estimación de Costos por Fase

### 8.1 Piloto (Actual — Docker Compose)

| Recurso | Costo Mensual Estimado |
|---|---|
| Servidor (4 vCPU, 8 GB, 100 GB SSD) | $50-80 USD |
| Dominio + SSL | $2 USD |
| **Total** | **~$52-82 USD/mes** |

### 8.2 Pre-Producción

| Recurso | Costo Mensual Estimado |
|---|---|
| FastAPI (3 instancias, 2 vCPU c/u) | $90 USD |
| PostgreSQL (4 vCPU, 8 GB) | $60 USD |
| Redis (2 vCPU, 1 GB) | $20 USD |
| Kafka (2 brokers, 2 vCPU c/u) | $80 USD |
| NLP (2 instancias, 4 vCPU c/u) | $120 USD |
| Load Balancer | $20 USD |
| CDN | $10 USD |
| **Total** | **~$400 USD/mes** |

### 8.3 Producción

| Recurso | Costo Mensual Estimado |
|---|---|
| K8s cluster (5-10 nodes) | $500 USD |
| PostgreSQL RDS Multi-AZ | $300 USD |
| ElastiCache Redis | $150 USD |
| MSK Kafka (3 brokers) | $400 USD |
| NLP GPU instances (3) | $600 USD |
| CDN global | $50 USD |
| Monitoring (Prometheus/Grafana) | $100 USD |
| **Total** | **~$2,100 USD/mes** |

### 8.4 Alta Disponibilidad

| Recurso | Costo Mensual Estimado |
|---|---|
| K8s multi-AZ (2 regiones) | $2,000 USD |
| PostgreSQL RDS cross-region | $800 USD |
| ElastiCache cross-region | $400 USD |
| MSK multi-AZ + standby | $1,000 USD |
| NLP GPU multi-AZ | $1,200 USD |
| CDN + DNS failover | $100 USD |
| DR backup cross-region | $200 USD |
| **Total** | **~$5,700 USD/mes** |

---

## 9. Roadmap de Escalabilidad

```
Fase 0 (Actual)          Fase 1 (0-3m)           Fase 2 (3-9m)           Fase 3 (9-18m)
───────────────          ──────────────           ──────────────           ───────────────
Docker Compose     →     Multi-instance     →    Kubernetes HPA    →    Multi-region
1 FastAPI          →     3 FastAPI          →    5-15 FastAPI       →   Multi-AZ K8s
1 PostgreSQL       →     Vertical DB        →    Streaming Rep     →   Managed + Cross-region
1 Redis            →     Vertical Redis     →    Sentinel          →   Managed Cluster
1 Kafka broker     →     2 Kafka brokers    →    3 Kafka brokers   →   Managed Multi-AZ
CPU NLP            →     2x CPU NLP         →    GPU NLP           →   GPU Multi-AZ
~50 usuarios       →     ~300 usuarios      →    ~3,000 usuarios   →   ~10,000+ usuarios
$52-82/mes         →     ~$400/mes          →    ~$2,100/mes       →   ~$5,700/mes
```

---

## 10. Criterios de Decisión para Transiciones

### 10.1 Piloto → Pre-Producción

| Criterio | Umbral |
|---|---|
| Usuarios concurrentes >50 | Sí |
| Eventos/día >10,000 | Sí |
| Necesidad de alta disponibilidad parcial | Sí |
| Aprobación de stakeholders | Sí |

### 10.2 Pre-Producción → Producción

| Criterio | Umbral |
|---|---|
| Usuarios concurrentes >300 | Sí |
| Datos >50 GB | Sí |
| Requisito de SLA >99.5% | Sí |
| Cumplimiento normativo requerido | Sí |

### 10.3 Producción → Alta Disponibilidad

| Criterio | Umbral |
|---|---|
| Usuarios concurrentes >3,000 | Sí |
| Datos >500 GB | Sí |
| Requisito de SLA >99.9% | Sí |
| Presencia multi-región requerida | Sí |
| Disaster Recovery RTO <1 hora | Sí |

---

## 11. Plan de Acción Inmediato

| # | Acción | Prioridad | Timeline | Responsable |
|---|---|---|---|---|
| 1 | Implementar health checks para todas las dependencias | Alta | 1 semana | Backend |
| 2 | Agregar métricas de Prometheus ( FastAPI, PostgreSQL, Redis) | Alta | 2 semanas | DevOps |
| 3 | Configurar alertas de capacidad (CPU, conexiones, latencia) | Alta | 2 semanas | DevOps |
| 4 | Documentar proceso de escalado manual para Fase 1 | Media | 1 semana | DevOps |
| 5 | Implementar graceful shutdown en FastAPI | Media | 1 semana | Backend |
| 6 | Configurar connection pooling por entorno | Media | 1 semana | Backend |
| 7 | Evaluar migración a Kubernetes (Fase 2) | Media | 1 mes | DevOps |
| 8 | Benchmark de NLP pipeline con datos reales | Alta | 2 semanas | ML |
| 9 | Implementar cache warming para consultas frecuentes | Media | 1 semana | Backend |
| 10 | Definir SLO/SLA por fase | Alta | 1 semana | Management |

---

## 12. Conclusión

La arquitectura actual de OSINT Intel (Docker Compose, nodo único) es adecuada para fase piloto con hasta 50 usuarios. La naturaleza stateless de FastAPI permite escalado horizontal lineal, que es la estrategia principal de escalabilidad.

Los cuellos de botella más críticos son:
1. **NLP Pipeline (CPU-bound)** — Requiere GPU para producción.
2. **Kafka broker único** — Sin tolerancia a fallos.
3. **PostgreSQL sin replicación** — Sin failover automático.

La estrategia en 4 fases permite escalar gradualmente desde ~$52/mes (piloto) hasta ~$5,70/mes (HA multi-región), con métricas claras de decisión para cada transición.
