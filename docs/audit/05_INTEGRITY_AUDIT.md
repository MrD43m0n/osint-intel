# Auditoría de Integridad de Datos — OSINT Intel

**Fecha:** 2026-07-19
**Versión del sistema:** OSINT Intel v1.0
**Alcance:** Integridad de datos, trazabilidad pipelines, consistencia en almacenamiento
**Clasificación:** CONFIDENCIAL — Uso interno

---

## 1. Resumen Ejecutivo

Esta auditoría evalúa los controles de integridad de datos implementados en la plataforma OSINT Intel, incluyendo hashing de contenido, trazabilidad de pipelines, versionado del motor de riesgos, restricciones de base de datos y auditoría de operaciones. El sistema cuenta con mecanismos sólidos de trazabilidad pero presenta brechas en verificación de backups, validación de datos y deduplicación.

| Métrica | Estado |
|---|---|
| Content Hash (SHA-256) | Implementado |
| Pipeline Trace ID | Implementado |
| Risk Engine Versioning | v2.3.0 |
| Índices Compuestos | 3 activos |
| Audit Logging con correlation_id | Implementado |
| Verificación de Integridad en Restores | **No implementado** |
| Capa de Validación de Datos | **No implementada** |
| Deduplicación Avanzada | **No implementada** |

---

## 2. Content Hash — SHA-256

### 2.1 Implementación Actual

El sistema implementa hashes SHA-256 sobre los campos más representativos de cada modelo principal para garantizar la integridad del contenido.

#### Módulo: `utils/content_hash.py`

| Modelo | Campos incluidos en el hash | Resultado |
|---|---|---|
| `Event` | `title \| type \| summary` | SHA-256 hex digest |
| `RawItem` | `title \| content \| source` | SHA-256 hex digest |

### 2.2 Mecanismo Técnico

```python
# utils/content_hash.py (esquema conceptual)
import hashlib

def compute_content_hash(model_instance: dict) -> str:
    """
    Genera hash SHA-256 concatenando campos representativos.
    Separador: pipe '|' para evitar colisiones por concatenación.
    """
    raw = "|".join([
        model_instance.get("title", ""),
        model_instance.get("type", ""),      # Event únicamente
        model_instance.get("summary", ""),    # Event únicamente
        model_instance.get("content", ""),    # RawItem únicamente
        model_instance.get("source", ""),     # RawItem únicamente
    ])
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()
```

### 2.3 Evaluación

| Criterio | Estado | Observación |
|---|---|---|
| Algoritmo criptográfico | SHA-256 | Adecuado para integridad |
| Separador de campos | Pipe `\|` | Reduce riesgo de colisión |
| Codificación | UTF-8 | Correcto para contenido en español |
| Recalculo automático | Pendiente verificación | Debe recalcularse en cada escritura |
| Comparación entre versiones | No expuesto | Oportunidad de mejora |

### 2.4 Hallazgos

- **I-001:** El content hash se genera correctamente con SHA-256 sobre campos representativos de Event y RawItem.
- **I-002:** No se verifica el hash durante restauraciones de backup, lo que permite restaurar datos corruptos sin detección.
- **I-003:** No existe comparación de hashes entre versiones de un mismo registro para detectar alteraciones.

### 2.5 Recomendaciones

| Prioridad | Acción | Esfuerzo |
|---|---|---|
| Alta | Verificar content hashes durante `restore.sh` | Bajo |
| Media | Exponer hash actual en respuestas API de Event y RawItem | Bajo |
| Media | Comparar hash anterior vs. nuevo al actualizar registros | Medio |
| Baja | Implementar Merkle tree para verificación de integridad de colecciones completas | Alto |

---

## 3. Pipeline Trace ID

### 3.1 Implementación Actual

Cada item procesado recibe un UUID de trazabilidad que persiste a lo largo de todo el pipeline Kafka: **ingestión → NLP → eventos → evaluación de riesgo**.

### 3.2 Flujo de Trazabilidad

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐     ┌──────────────┐
│  INGESTIÓN  │────▶│  NLP/Proces │────▶│  GENERACIÓN │────▶│  RISK ENGINE │
│  (Kafka)    │     │  (spaCy +   │     │  DE EVENTOS │     │  v2.3.0      │
│  trace_id   │     │  sentencetr)│     │  trace_id   │     │  trace_id    │
└─────────────┘     └─────────────┘     └─────────────┘     └──────────────┘
      │                   │                   │                    │
      ▼                   ▼                   ▼                    ▼
   [Kafka Header]    [Kafka Header]    [Stored in Event]    [Stored in Risk]
```

### 3.3 Evaluación

| Criterio | Estado | Observación |
|---|---|---|
| UUID v4 | Correcto | Estándar para trazabilidad |
| Propagación completa | Implementado | Ingestión → NLP → Events → Risk |
| Persistencia en DB | Implementado | Almacena en modelos correspondientes |
| Consultabilidad | Pendiente | No hay endpoint de trazabilidad por trace_id |
| Correlación cross-pipeline | Parcial | correlation_id en AuditLog complementa |

### 3.4 Hallazgos

- **I-004:** El trace_id sigue correctamente al item a través de los 4 stages del pipeline.
- **I-005:** No existe endpoint que permita consultar el historial completo de un trace_id específico.
- **I-006:** Los logs estructurados en JSON incluyen el trace_id, facilitando correlación en herramientas externas.

### 3.5 Recomendaciones

| Prioridad | Acción | Esfuerzo |
|---|---|---|
| Media | Crear endpoint `GET /api/v1/trace/{trace_id}` que muestre el historial completo del item | Medio |
| Media | Agregar dashboard de trazabilidad en frontend | Medio |
| Baja | Implementar TTL configurable para retención de trace_ids en logs | Bajo |

---

## 4. Risk Engine — Versionado

### 4.1 Implementación Actual

El motor de riesgos se identifica con versión **v2.3.0** y está incluido en cada respuesta que involucra evaluación de riesgo.

### 4.2 Detalle de Versionado

| Campo | Valor |
|---|---|
| Versión actual | v2.3.0 |
| Versionado en respuestas | Sí — campo `risk_engine_version` |
| Componentes incluidos | Spike detection, embeddings similarity |
| Modelos de embeddings | sentence-transformers |
| Detección de spikes | Implementada en risk engine |

### 4.3 Evaluación

| Criterio | Estado | Observación |
|---|---|---|
| Versionado explícito | Implementado | v2.3.0 en cada respuesta |
| Histórico de versiones | No implementado | Sin changelog formal |
| Rollback de versiones | No implementado | Sin mecanismo de reversión |
| A/B testing de modelos | No implementado | Oportunidad futura |

### 4.4 Hallazgos

- **I-007:** El versionado v2.3.0 permite identificar qué versión del motor generó cada evaluación de riesgo.
- **I-008:** No existe mecanismo de rollback si una nueva versión introduce regresiones.
- **I-009:** No se almacena el histórico de versiones del motor de riesgos.

---

## 5. Índices Compuestos

### 5.1 Índices Implementados

| Índice | Tabla | Columnas | Propósito |
|---|---|---|---|
| `idx_events_spike_risk` | events | spike_flag, risk_score | Consultas de eventos de alto riesgo |
| `idx_incidents_status_risk` | incidents | status, risk_level | Gestión de incidentes por severidad |
| `idx_incidents_type_status` | incidents | type, status | Filtrado por tipo y estado |

### 5.2 Evaluación

| Criterio | Estado | Observación |
|---|---|---|
| Cobertura de consultas frecuentes | Buena | Cubre filtrados principales |
| Composición correcta | Verificado | Columnas de mayor selectividad primero |
| Impacto en escritura | Aceptable | 3 índices adicionales |
| Mantenimiento automático | PostgreSQL | VACUUM/ANALYZE automático |

### 5.3 Hallazgos

- **I-010:** Los 3 índices compuestos cubren los patrones de consulta más frecuentes del sistema.
- **I-011:** No se monitorea el uso real de índices (falta `pg_stat_user_indexes` en métricas).

### 5.4 Recomendaciones

| Prioridad | Acción | Esfuerzo |
|---|---|---|
| Media | Exponer métricas de uso de índices vía `/admin/stats` | Bajo |
| Baja | Evaluar índices adicionales basados en logs de queries lentas | Medio |

---

## 6. Auditoría de Operaciones (AuditLog)

### 6.1 Modelo AuditLog

| Campo | Tipo | Descripción |
|---|---|---|
| `correlation_id` | UUID | Vincula todas las operaciones relacionadas |
| `outcome` | Enum | Éxito/fallo de la operación |
| `timestamp` | DateTime | Momento精确o de la operación |
| `user_id` | FK | Usuario que realizó la operación |
| `action` | String | Acción ejecutada |
| `resource` | String | Recurso afectado |

### 6.2 Evaluación

| Criterio | Estado | Observación |
|---|---|---|
| correlation_id | Implementado | Permite trazabilidad cross-operaciones |
| Outcome tracking | Implementado | Registra éxito/fallo |
| Timestamps | Implementados | Con zona horaria |
| Retención de logs | Configurable | BACKUP_RETENTION_DAYS=30 |
| Inmutabilidad | **No garantizada** | Logs almacenados en PostgreSQL mutable |

### 6.3 Hallazgos

- **I-012:** El correlation_id permite reconstruir la cadena completa de operaciones para una solicitud.
- **I-013:** Los logs de auditoría son mutables (almacenados en tabla PostgreSQL regular).
- **I-014:** No se implementa write-ahead logging independiente para auditoría.

### 6.4 Recomendaciones

| Prioridad | Acción | Esfuerzo |
|---|---|---|
| Alta | Implementar inmutabilidad de AuditLog (append-only, sin UPDATE/DELETE) | Medio |
| Media | Agregar constraint de integridad para prevenir borrado de registros de auditoría | Bajo |
| Baja | Evaluar envío de audit logs a sistema externo (SIEM) | Alto |

---

## 7. Restricciones de Base de Datos

### 7.1 Modelos SQLAlchemy

El sistema utiliza SQLAlchemy ORM con tipos definidos para garantizar integridad a nivel de esquema:

| Modelo | Restricciones Principales | Tipos |
|---|---|---|
| `Event` | PK, content_hash, tipado de campos | UUID, String, Float, DateTime |
| `RawItem` | PK, content_hash, source obligatorio | UUID, String, Text, DateTime |
| `Alert` | PK, nivel de severidad, FK a Event | UUID, Enum, FK |
| `AuditLog` | PK, correlation_id, outcome | UUID, String, Enum |
| `User` | PK, unique email, role enum | UUID, String, Enum |
| `SituationReport` | PK, campos de reporte | UUID, Text, DateTime |
| `Incident` | PK, status, risk_level, type | UUID, Enum, Float |
| `OwnUnit` | PK, información de unidad | UUID, String |
| `CriticalAsset` | PK, clasificación de activo | UUID, String, Float |
| `Geofence` | PK, geometría | UUID, Geometry, Float |

### 7.2 Evaluación

| Criterio | Estado | Observación |
|---|---|---|
| Tipado estricto | Implementado | SQLAlchemy define tipos |
| Constraints NOT NULL | Parcial | Depende de modelo |
| Constraints UNIQUE | Parcial | email en User |
| Foreign Keys | Implementados | Relaciones entre modelos |
| Migraciones | Pendiente verificación | Alembic u otro tool |
| Validación a nivel de aplicación | Parcial | Sin capa dedicada |

### 7.3 Hallazgos

- **I-015:** Los modelos SQLAlchemy proporcionan tipado consistente pero carecen de validación comprehensiva.
- **I-016:** No se verifica integridad referencial a nivel de aplicación más allá de lo que ofrece SQLAlchemy.
- **I-017:** No existe capa de validación de datos (e.g., Pydantic schemas) dedicada a integridad antes de persistir.

---

## 8. Resumen de Hallazgos

| ID | Hallazgo | Severidad | Estado |
|---|---|---|---|
| I-001 | Content hash SHA-256 correctamente implementado | Informativo | Resuelto |
| I-002 | Sin verificación de hash en restores | **Alta** | Abierto |
| I-003 | Sin comparación de hashes entre versiones | Media | Abierto |
| I-004 | Trace ID propaga correctamente en pipeline | Informativo | Resuelto |
| I-005 | Sin endpoint de trazabilidad por trace_id | Media | Abierto |
| I-006 | Logs estructurados con trace_id | Informativo | Resuelto |
| I-007 | Risk engine versionado v2.3.0 | Informativo | Resuelto |
| I-008 | Sin mecanismo de rollback de versiones | Media | Abierto |
| I-009 | Sin histórico de versiones del motor | Baja | Abierto |
| I-010 | Índices compuestos cubren consultas frecuentes | Informativo | Resuelto |
| I-011 | Sin monitoreo de uso de índices | Media | Abierto |
| I-012 | correlation_id permite trazabilidad cross-operaciones | Informativo | Resuelto |
| I-013 | AuditLog es mutable | **Alta** | Abierto |
| I-014 | Sin write-ahead logging independiente | Media | Abierto |
| I-015 | Tipado consistente pero sin validación comprehensiva | Media | Abierto |
| I-016 | Sin verificación de integridad referencial extendida | Baja | Abierto |
| I-017 | Sin capa dedicada de validación de datos | **Alta** | Abierto |

---

## 9. Plan de Remediación

### Fase 1 — Corto Plazo (0-30 días)

| # | Acción | Hallazgo | Responsable |
|---|---|---|---|
| 1 | Implementar verificación SHA-256 en `restore.sh` | I-002 | Backend |
| 2 | Agregar constraint `CHECK` para prevenir DELETE en AuditLog | I-013 | Backend |
| 3 | Crear schema Pydantic dedicado para validación de entrada | I-017 | Backend |

### Fase 2 — Mediano Plazo (30-90 días)

| # | Acción | Hallazgo | Responsable |
|---|---|---|---|
| 4 | Crear endpoint `GET /api/v1/trace/{trace_id}` | I-005 | Backend |
| 5 | Exponer métricas de uso de índices | I-011 | DevOps |
| 6 | Implementar comparación de hashes en actualizaciones | I-003 | Backend |
| 7 | Agregar mecanismo de versionado y rollback del risk engine | I-008 | ML/Backend |

### Fase 3 — Largo Plazo (90+ días)

| # | Acción | Hallazgo | Responsable |
|---|---|---|---|
| 8 | Evaluar sistema SIEM para audit logs | I-014 | Seguridad |
| 9 | Implementar Merkle tree para verificación de colecciones | I-003 | Backend |

---

## 10. Conclusión

La plataforma OSINT Intel cuenta con una base sólida de integridad de datos mediante content hashing (SHA-256), trazabilidad completa de pipelines (UUID trace_id), y audit logging con correlation_id. Las principales áreas de mejora se concentran en:

1. **Verificación de integridad en restores** — crítico para garantizar que backups restaurados no estén corruptos.
2. **Inmutabilidad de AuditLog** — los logs de auditoría deben ser append-only para cumplir con estándares de cumplimiento.
3. **Capa de validación de datos** — se requiere validación explícita antes de persistir para prevenir datos inválidos.

Con la implementación del plan de remediación propuesto, el sistema alcanzará un nivel de integridad de datos adecuado para operaciones de inteligencia en el contexto de seguridad nacional peruana.
