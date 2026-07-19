# Plan de Backup y Recuperación ante Desastres — OSINT Intel

## 1. Resumen ejecutivo

Este documento evalúa la estrategia actual de backups del proyecto OSINT Intel, identifica carencias en recuperación ante desastres (Disaster Recovery) y propone un plan de evolución por fases. El sistema actual depende de scripts manuales de `pg_dump` sin automatización, sin sitio DR y sin pruebas de recuperación formales.

**Objetivo:** Garantizar la continuidad operativa del sistema ante fallos de datos, hardware o catástrofes, con objetivos claros de RPO y RTO por fase de madurez.

## 2. Estado actual

### 2.1 Componentes de backup

| Componente | Herramienta | Estado | Automatización |
|---|---|---|---|
| Base de datos PostgreSQL 15 | `pg_dump` via `backup.sh` | Implementado | Manual |
| Base de datos PostgreSQL 15 | `restore.sh` | Implementado | Manual |
| Datos exportables | `GET /admin/export/events` | Implementado | On-demand |
| Alertas exportables | `GET /admin/export/alerts` | Implementado | On-demand |
| Estado de backups | `GET /admin/backup/status` | Implementado | Consulta |
| Retención de datos | Configurable (default 30 días) | Implementado | Automática |

### 2.2 Scripts de backup

#### backup.sh

```bash
#!/bin/bash
# Script de backup de PostgreSQL
BACKUP_DIR="/backups"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
PGDATABASE="${POSTGRES_DB:-osint_intel}"
BACKUP_FILE="${BACKUP_DIR}/${PGDATABASE}_${TIMESTAMP}.sql.gz"

mkdir -p "$BACKUP_DIR"

pg_dump -h "$POSTGRES_HOST" -U "$POSTGRES_USER" -d "$PGDATABASE" \
  --no-owner --no-acl | gzip > "$BACKUP_FILE"

echo "Backup completado: $BACKUP_FILE"
echo "Tamaño: $(du -h "$BACKUP_FILE" | cut -f1)"
```

#### restore.sh

```bash
#!/bin/bash
# Script de restauración de PostgreSQL
BACKUP_FILE="$1"

if [ -z "$BACKUP_FILE" ]; then
  echo "Uso: ./restore.sh <archivo_backup.sql.gz>"
  exit 1
fi

gunzip -c "$BACKUP_FILE" | psql -h "$POSTGRES_HOST" -U "$POSTGRES_USER" -d "$POSTGRES_DB"

echo "Restauración completada desde: $BACKUP_FILE"
```

### 2.3 Endpoints de exportación

| Endpoint | Método | Función | Formato |
|---|---|---|---|
| `GET /admin/export/events` | GET | Exportar eventos | JSON/CSV |
| `GET /admin/export/alerts` | GET | Exportar alertas | JSON/CSV |
| `GET /admin/backup/status` | GET | Estado de backups recientes | JSON |

### 2.4 Retención de datos

| Parámetro | Valor | Configuración |
|---|---|---|
| Retención de eventos | 30 días (default) | Configurable |
| Retención de alertas | 30 días (default) | Configurable |
| Retención de backups | No definido | Pendiente |
| Retención de logs | Depende del motor del contenedor | No gestionado |

### 2.5 Datos que NO se respaldan

| Componente | Datos | Estado de backup |
|---|---|---|
| Redis 7 | Cache, sesiones, rate limits | No respaldado (volátil por diseño) |
| Apache Kafka 7.5 | Topics, offsets de consumidores | No respaldado explícitamente |
| Archivos locales | Logs, archivos temporales | No respaldados |
| spaCy models | Modelo `es_core_news_sm` | Reconstruible (re-descargable) |
| sentence-transformers | Embeddings del modelo | Reconstruible (re-descargable) |

## 3. Carencias detectadas

### 3.1 Sin automatización de backups

| Aspecto | Problema |
|---|---|
| Frecuencia | Manual, depende de que alguien ejecute `backup.sh` |
| Horario | No programado, puede ejecutarse en horas pico |
| Monitoreo | No se verifica si el backup fue exitoso |
| Notificación | No se notifica al administrador sobre el resultado |

### 3.2 Sin sitio de Disaster Recovery (DR)

| Aspecto | Problema |
|---|---|
| Ubicación | Solo una ubicación (probablemente un solo servidor/Docker host) |
| Réplica | Sin réplica de PostgreSQL a otra región/availability zone |
| DNS | Sin DNS failover |
| Georreferencia | Sin redundancia geográfica |

### 3.3 Sin pruebas de recuperación

| Aspecto | Problema |
|---|---|
| Testing de restore | Nunca se ha probado restaurar un backup completo |
| Time to recover | Desconocido (no medido) |
| Integridad de datos | No se verifica checksum post-restauración |
| Documentación de DR | No existe procedimiento formal |

### 3.4 Sin point-in-time recovery (PITR)

| Aspecto | Problema |
|---|---|
| WAL archiving | No configurado |
| PITR | No posible — solo se puede restaurar al último `pg_dump` |
| Granularidad de pérdida | Hasta 24 horas (si backup diario) o más |

### 3.5 Kafka sin protección

| Aspecto | Problema |
|---|---|
| Consumer offsets | En Kafka interno, no exportados |
| Topics retention | Configurada en Kafka, no gestionada externamente |
| Reconstrucción | Si Kafka pierde datos, el pipeline se detiene |

## 4. Análisis de RPO y RTO

### 4.1 Definiciones

| Término | Definición |
|---|---|
| **RPO** (Recovery Point Objective) | Máxima cantidad de datos que se puede perder |
| **RTO** (Recovery Time Objective) | Máximo tiempo aceptable de inactividad |

### 4.2 RPO y RTO actuales

| Escenario | RPO actual | RTO actual | Aceptable para producción |
|---|---|---|---|
| Fallo de base de datos | Último `pg_dump` (24h) | Horas (restauración manual) | No |
| Pérdida del servidor | Último `pg_dump` (24h) | Horas a días (reconstrucción) | No |
| Corrupción de datos | Último `pg_dump` (24h) | Horas (restauración + verificación) | No |
| Pérdida regional | Sin DR | Indefinido (reconstrucción completa) | No |

### 4.3 RPO y RTO objetivo por fase

| Fase | RPO objetivo | RTO objetivo | Estrategia |
|---|---|---|---|
| Piloto (actual) | 24 horas | 4-8 horas | `pg_dump` diario manual |
| Producción | 15 minutos | 1-2 horas | WAL archiving + backup automatizado |
| Estado | 5 minutos | 30 minutos | Réplica streaming + DR cross-region |

## 5. Recomendaciones

### 5.1 Backup automatizado con cron

#### Implementación propuesta

```bash
# /etc/cron.d/osint-backup
# Backup diario a las 02:00 AM (hora del servidor)
0 2 * * * root /opt/osint-intel/scripts/backup.sh >> /var/log/osint-backup.log 2>&1

# Backup semanal completo (domingo)
0 3 * * 0 root /opt/osint-intel/scripts/backup-full.sh >> /var/log/osint-backup.log 2>&1

# Limpieza de backups antiguos (>30 días)
0 4 * * * root /opt/osint-intel/scripts/cleanup-old-backups.sh >> /var/log/osint-backup.log 2>&1
```

#### backup.sh mejorado

```bash
#!/bin/bash
set -euo pipefail

BACKUP_DIR="/backups"
RETENTION_DAYS=30
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
PGDATABASE="${POSTGRES_DB:-osint_intel}"
BACKUP_FILE="${BACKUP_DIR}/${PGDATABASE}_${TIMESTAMP}.sql.gz"
LOG_FILE="/var/log/osint-backup.log"

log() { echo "[$(date -Iseconds)] $1" | tee -a "$LOG_FILE"; }

log "Iniciando backup de $PGDATABASE"

mkdir -p "$BACKUP_DIR"

# Backup con compresión
if pg_dump -h "$POSTGRES_HOST" -U "$POSTGRES_USER" -d "$PGDATABASE" \
  --no-owner --no-acl --format=custom | gzip > "$BACKUP_FILE"; then
  
  SIZE=$(du -h "$BACKUP_FILE" | cut -f1)
  log "Backup completado: $BACKUP_FILE ($SIZE)"
  
  # Verificar integridad
  if gzip -t "$BACKUP_FILE"; then
    log "Integridad verificada OK"
  else
    log "ERROR: Backup corrupto detectado"
    exit 1
  fi
else
  log "ERROR: Fallo en pg_dump"
  exit 1
fi

# Limpiar backups antiguos
find "$BACKUP_DIR" -name "*.sql.gz" -mtime +$RETENTION_DAYS -delete
BACKUPS_REMAINING=$(find "$BACKUP_DIR" -name "*.sql.gz" | wc -l)
log "Backups en directorio: $BACKUPS_REMAINING"
```

### 5.2 Point-in-time recovery (PITR)

#### Configuración de WAL archiving

```ini
# postgresql.conf
wal_level = replica
archive_mode = on
archive_command = 'test ! -f /archive/%f && cp %p /archive/%f'
max_wal_senders = 3
wal_keep_size = 1GB
```

#### Script de restauración PITR

```bash
#!/bin/bash
# Restauración Point-in-Time Recovery
# Uso: ./restore-pitr.sh <backup_file> <target_timestamp>

BACKUP_FILE="$1"
TARGET_TIME="$2"

# Restaurar base backup
gunzip -c "$BACKUP_FILE" | pg_restore -h "$POSTGRES_HOST" -U "$POSTGRES_USER" -d "$POSTGRES_DB"

# Configurar recovery
cat > /tmp/recovery.conf << EOF
restore_command = 'cp /archive/%f %p'
recovery_target_time = '$TARGET_TIME'
recovery_target_action = 'promote'
EOF

# Reiniciar PostgreSQL para iniciar recovery
pg_ctlcluster 15 main restart
```

### 5.3 Réplica de PostgreSQL

#### Configuración de réplica streaming

```yaml
# docker-compose.yml (adición)
db-replica:
  image: postgres:15
  environment:
    POSTGRES_PRIMARY_HOST: db
    POSTGRES_REPLICA_USER: replicator
  volumes:
    - pgdata_replica:/var/lib/postgresql/data
  command: >
    bash -c "
      until pg_isready -h db; do sleep 1; done;
      pg_basebackup -h db -U replicator -D /var/lib/postgresql/data -R;
      pg_ctl start
    "
```

### 5.4 Backup de Kafka

```bash
#!/bin/bash
# Backup de offsets y metadata de Kafka
KAFKA_CONTAINER="osint-intel-kafka-1"
BACKUP_DIR="/backups/kafka"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)

mkdir -p "$BACKUP_DIR"

# Exportar offsets de consumer groups
docker exec "$KAFKA_CONTAINER" kafka-consumer-groups.sh \
  --bootstrap-server localhost:9092 \
  --list | while read group; do
    docker exec "$KAFKA_CONTAINER" kafka-consumer-groups.sh \
      --bootstrap-server localhost:9092 \
      --group "$group" \
      --describe > "$BACKUP_DIR/${group}_offsets_${TIMESTAMP}.txt"
done

# Exportar configuración de topics
docker exec "$KAFKA_CONTAINER" kafka-topics.sh \
  --bootstrap-server localhost:9092 \
  --list | while read topic; do
    docker exec "$KAFKA_CONTAINER" kafka-topics.sh \
      --bootstrap-server localhost:9092 \
      --describe --topic "$topic" > "$BACKUP_DIR/${topic}_config_${TIMESTAMP}.txt"
done
```

### 5.5 Verificación post-backup

```bash
#!/bin/bash
# Verificación de integridad del backup
BACKUP_FILE="$1"

log "Verificando backup: $BACKUP_FILE"

# 1. Verificar que el archivo no está corrupto
if ! gzip -t "$BACKUP_FILE"; then
  echo "FALLO: Archivo corrupto"
  exit 1
fi

# 2. Verificar que contiene tablas esperadas
TABLES=$(gunzip -c "$BACKUP_FILE" | pg_restore --list 2>/dev/null | grep "table" | wc -l)
if [ "$TABLES" -lt 5 ]; then
  echo "FALLO: Pocas tablas encontradas ($TABLES)"
  exit 1
fi

# 3. Verificar tamaño razonable
SIZE_KB=$(du -k "$BACKUP_FILE" | cut -f1)
if [ "$SIZE_KB" -lt 10 ]; then
  echo "FALLO: Backup demasiado pequeño (${SIZE_KB}KB)"
  exit 1
fi

echo "OK: Backup verificado ($TABLES tablas, ${SIZE_KB}KB)"
```

### 5.6 Procedimiento de Disaster Recovery

#### Runbook de recuperación

| Paso | Acción | Tiempo estimado | Responsable |
|---|---|---|---|
| 1 | Detectar fallo y confirmar alcance | 5-15 min | On-call |
| 2 | Notificar a stakeholders | 5 min | On-call |
| 3 | Evaluar si se necesita DR o solo restore | 10 min | Lead |
| 4a | **Restore simple:** ejecutar `restore.sh` con último backup | 30-60 min | DBA |
| 4b | **DR completo:** activar sitio DR, failover DNS | 1-2 horas | Infra |
| 5 | Verificar integridad de datos post-restauración | 15-30 min | QA |
| 6 | Verificar funcionalidad de la aplicación | 15-30 min | Dev |
| 7 | Actualizar incident report | 15 min | Lead |

#### Checklist pre-DR

- [ ] Backup más reciente verificado
- [ ] Réplica de PostgreSQL sincronizada (si aplica)
- [ ] DNS failover configurado y probado
- [ ] Variables de entorno del sitio DR actualizadas
- [ ] Kafka topics recreados (si aplica)
- [ ] SSL/TLS certificates válidos en sitio DR
- [ ] Contactos de emergencia actualizados

## 6. Plan de evolución por fase

### Fase Piloto (actual)

| Aspecto | Estado | Acción |
|---|---|---|
| `pg_dump` manual | Implementado | Mantener, documentar procedimiento |
| Exportación admin | Implementado | Mantener como backup adicional |
| Retención 30 días | Implementado | Mantener |
| **Total piloto** | **Suficiente** | Aceptar RPO=24h, RTO=4-8h |

### Fase Producción

| Aspecto | Estado | Acción requerida |
|---|---|---|
| Backup automatizado (cron) | Pendiente | Configurar cron con `backup.sh` mejorado |
| Verificación post-backup | Pendiente | Implementar script de verificación |
| WAL archiving | Pendiente | Configurar PostgreSQL para PITR |
| Backup de Kafka | Pendiente | Script de exportación de offsets |
| Notificación de fallos | Pendiente | Alerta si backup falla |
| Pruebas de restore | Pendiente | Ejecutar restore en staging mensualmente |

### Fase Estado (Madurez completa)

| Aspecto | Estado | Acción requerida |
|---|---|---|
| Réplica streaming PostgreSQL | Pendiente | Configurar réplica async/sync |
| DR cross-region | Pendiente | Infraestructura en segunda región |
| DNS failover | Pendiente | Route53/CloudFlare con health checks |
| Geo-redundancia | Pendiente | Réplica en zona geográfica distinta |
| DR testing automatizado | Pendiente | Ejercicios de DR trimestrales |
| RPO 5 min / RTO 30 min | Pendiente | Réplica streaming + automation |

## 7. Stack tecnológico propuesto

```
┌──────────────────────────────────────────────────────────────┐
│                   BACKUP & DR STACK                           │
├──────────────────────────────────────────────────────────────┤
│                                                              │
│  PRIMARY SITE                  SECONDARY SITE                │
│  ┌─────────────┐               ┌─────────────┐               │
│  │ PostgreSQL  │──WAL stream──►│ PostgreSQL  │               │
│  │ Primary     │               │ Replica     │               │
│  └──────┬──────┘               └─────────────┘               │
│         │                                                    │
│  ┌──────┴──────┐               ┌─────────────┐               │
│  │   pg_dump   │────copy──────►│   Offsite   │               │
│  │  (cron 2AM) │               │   Storage   │               │
│  └──────┬──────┘               └─────────────┘               │
│         │                                                    │
│  ┌──────┴──────┐               ┌─────────────┐               │
│  │   Kafka     │──mirror──────►│   Kafka     │               │
│  │  (primary)  │               │  (secondary)│               │
│  └─────────────┘               └─────────────┘               │
│                                                              │
│  ┌─────────────────────────────────────────────────────────┐ │
│  │              Cron Jobs                                  │ │
│  │  02:00 - backup.sh (pg_dump)                           │ │
│  │  03:00 - backup-full.sh (weekly)                       │ │
│  │  04:00 - cleanup-old-backups.sh                        │ │
│  │  */5  - verify-backup.sh (checksum)                    │ │
│  └─────────────────────────────────────────────────────────┘ │
│                                                              │
│  ┌─────────────────────────────────────────────────────────┐ │
│  │              Monitoring                                 │ │
│  │  - Backup success/failure alerts                        │ │
│  │  - Replica lag monitoring                               │ │
│  │  - Disk usage alerts                                    │ │
│  └─────────────────────────────────────────────────────────┘ │
│                                                              │
└──────────────────────────────────────────────────────────────┘
```

## 8. Estimación de esfuerzo

| Componente | Fase | Esfuerzo estimado | Dependencias |
|---|---|---|---|
| Backup automatizado (cron) | Producción | 1-2 días | Ninguna |
| Verificación post-backup | Producción | 1 día | Backup automatizado |
| WAL archiving | Producción | 2-3 días | PostgreSQL config |
| Backup de Kafka | Producción | 1-2 días | Ninguna |
| Pruebas de restore (staging) | Producción | 2-3 días | Staging environment |
| Réplica streaming | Estado | 3-5 días | WAL archiving |
| DR cross-region | Estado | 5-10 días | Infraestructura cloud |
| DNS failover | Estado | 2-3 días | DR cross-region |
| DR testing automatizado | Estado | 3-5 días | DR cross-region |

**Total estimado:** 20-34 días de desarrollo para backup y DR completo.

## 9. Prioridades

1. **Crítico:** Backup automatizado diario (minimizar riesgo de pérdida)
2. **Alto:** Verificación post-backup (garantizar integridad)
3. **Alto:** WAL archiving (habilitar PITR)
4. **Medio:** Backup de Kafka (proteger pipeline)
5. **Medio:** Pruebas de restore en staging (validar recuperabilidad)
6. **Bajo:** Réplica streaming (alta disponibilidad)
7. **Bajo:** DR cross-region (resiliencia geográfica)
