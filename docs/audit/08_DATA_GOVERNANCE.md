# Gobernanza de Datos — OSINT Intel

**Fecha:** 2026-07-19
**Versión del sistema:** OSINT Intel v1.0
**Alcance:** Clasificación, ciclo de vida, retención, exportación, cumplimiento normativo
**Clasificación:** CONFIDENCIAL — Uso interno

---

## 1. Resumen Ejecutivo

Este documento establece el marco de gobernanza de datos para la plataforma OSINT Intel, un sistema de inteligencia de fuentes abiertas enfocado en el contexto de seguridad peruana. Define la clasificación de datos, políticas de retención, mecanismos de exportación, trazabilidad de auditoría y cumplimiento con la Ley N° 29733 de Protección de Datos Personales.

| Aspecto | Estado Actual | Estado Objetivo |
|---|---|---|
| Tipos de datos | 10 modelos definidos | Clasificados por sensibilidad |
| Retención | Configurable (30 días backup) | Por tipo de dato y clasificación |
| Exportación | JSON/CSV via admin endpoints | Con auditoría y control de acceso |
| Audit trail | correlation_id + timestamps | Inmutable, con retención separada |
| Clasificación de datos | No implementada | 4 niveles formalizados |
| Lifecycle management | No implementada | Automatizado por clasificación |
| Cumplimiento normativo | No evaluado | Ley 29733 + evaluación EIPD |
| Anonimización | No implementada | Para datos de prueba y reportes públicos |

---

## 2. Inventario de Datos

### 2.1 Modelos de Datos Principales

| Modelo | Descripción | Registros Estimados (piloto) | Sensibilidad |
|---|---|---|---|
| `Event` | Eventos de inteligencia procesados | 10,000+ | **Alta** |
| `RawItem` | Items crudos antes de procesamiento | 50,000+ | **Media** |
| `Alert` | Alertas generadas por el sistema | 5,000+ | **Alta** |
| `Incident` | Incidentes de seguridad formalizados | 1,000+ | **Crítica** |
| `AuditLog` | Registro de todas las operaciones | 100,000+ | **Media** |
| `User` | Usuarios del sistema | 50-200 | **Alta** |
| `SituationReport` | Reportes de situación | 500+ | **Crítica** |
| `OwnUnit` | Unidades propias (organización) | 20-100 | **Media** |
| `CriticalAsset` | Activos críticos identificados | 100-500 | **Crítica** |
| `Geofence` | Geocercas definidas | 50-200 | **Alta** |

### 2.2 Detalle de Campos por Modelo

#### Event

| Campo | Tipo | Sensibilidad | Descripción |
|---|---|---|---|
| `id` | UUID | Baja | Identificador único |
| `title` | String | **Alta** | Título del evento |
| `type` | String | **Media** | Categoría del evento |
| `summary` | Text | **Alta** | Resumen del contenido |
| `risk_score` | Float | **Media** | Puntuación de riesgo |
| `spike_flag` | Boolean | **Media** | Flag de spike detected |
| `content_hash` | String | Baja | SHA-256 del contenido |
| `location` | String | **Alta** | Ubicación geográfica |
| `created_at` | DateTime | Baja | Timestamp de creación |

#### Incident

| Campo | Tipo | Sensibilidad | Descripción |
|---|---|---|---|
| `id` | UUID | Baja | Identificador único |
| `title` | String | **Crítica** | Título del incidente |
| `description` | Text | **Crítica** | Descripción detallada |
| `status` | Enum | **Media** | Estado del incidente |
| `risk_level` | Enum | **Media** | Nivel de riesgo |
| `type` | String | **Media** | Tipo de incidente |
| `location` | String | **Crítica** | Ubicación exacta |
| `created_at` | DateTime | Baja | Timestamp |

#### CriticalAsset

| Campo | Tipo | Sensibilidad | Descripción |
|---|---|---|---|
| `id` | UUID | Baja | Identificador único |
| `name` | String | **Crítica** | Nombre del activo |
| `description` | Text | **Crítica** | Descripción |
| `location` | String | **Crítica** | Ubicación exacta |
| `risk_score` | Float | **Alta** | Puntuación de riesgo |
| `asset_type` | String | **Media** | Tipo de activo |

#### User

| Campo | Tipo | Sensibilidad | Descripción |
|---|---|---|---|
| `id` | UUID | Baja | Identificador único |
| `email` | String | **Alta** | Correo electrónico |
| `hashed_password` | String | **Crítica** | Hash de contraseña |
| `role` | Enum | **Media** | Rol (admin/analyst/viewer) |
| `is_active` | Boolean | Baja | Estado de cuenta |
| `created_at` | DateTime | Baja | Timestamp |

---

## 3. Clasificación de Datos

### 3.1 Niveles de Clasificación

| Nivel | Descripción | Ejemplos | Controles Requeridos |
|---|---|---|---|
| **PÚBLICO** | Datos que pueden divulgarse sin restricción | Nombres de modelos, esquema general | Sin restricción |
| **INTERNO** | Datos para uso interno de la organización | Configuración, métricas de sistema | Acceso autenticado |
| **CONFIDENCIAL** | Datos sensibles que requieren protección | Emails, eventos, alertas, auditoría | RBAC + encriptación + auditoría |
| **SECRETO** | Datos de máxima sensibilidad | Incidentes, activos críticos, ubicaciones | RBAC estricto + cifrado + auditoría + control de acceso granular |

### 3.2 Asignación de Clasificación por Modelo

| Modelo | Clasificación Asignada | Justificación |
|---|---|---|
| `Event` | **CONFIDENCIAL** | Contiene inteligencia operacional |
| `RawItem` | **INTERNO** | Datos crudos, potencialmente sensibles |
| `Alert` | **CONFIDENCIAL** | Generadas a partir de análisis de riesgo |
| `Incident` | **SECRETO** | Información de seguridad nacional |
| `AuditLog` | **CONFIDENCIAL** | Registro de actividades del sistema |
| `User` | **CONFIDENCIAL** | Datos personales protegidos |
| `SituationReport` | **SECRETO** | Análisis de situación estratégico |
| `OwnUnit` | **INTERNO** | Información organizacional |
| `CriticalAsset` | **SECRETO** | Ubicación y estado de activos críticos |
| `Geofence` | **CONFIDENCIAL** | Definiciones geográficas operacionales |

### 3.3 Controles por Nivel

| Control | PÚBLICO | INTERNO | CONFIDENCIAL | SECRETO |
|---|---|---|---|---|
| Autenticación | No requerida | Requerida | Requerida | Requerida |
| Autorización | Ninguna | Cualquier rol | Analyst+ | Admin only |
| Cifrado en tránsito | Opcional | Recomendado | Requerido | Requerido |
| Cifrado en reposo | No requerido | No requerido | Recomendado | Requerido |
| Auditoría | No requerida | Básica | Completa | Completa + inmutable |
| Retención | Sin límite | Configurable | Obligatoria | Obligatoria |
| Exportación | Libre | Con registro | Con aprobación | Con aprobación + registro |

---

## 4. Políticas de Retención de Datos

### 4.1 Configuración Actual

| Parámetro | Valor | Descripción |
|---|---|---|
| `BACKUP_RETENTION_DAYS` | 30 días | Retención de backups PostgreSQL |
| `BACKUP_DIR` | `/backups/postgres` | Directorio de almacenamiento |

### 4.2 Política de Retención Propuesta

| Tipo de Dato | Retención Mínima | Retención Recomendada | Retención Máxima | Acción al Vencimiento |
|---|---|---|---|---|
| `Event` | 1 año | 3 años | 5 años | Archivar → Eliminar |
| `RawItem` | 6 meses | 1 año | 2 años | Eliminar |
| `Alert` | 1 año | 3 años | 5 años | Archivar → Eliminar |
| `Incident` | 5 años | 10 años | 20 años | Archivar (obligatorio) |
| `AuditLog` | 3 años | 5 años | 10 años | Archivar → Eliminar |
| `User` | Mientras activo | + 1 año tras baja | 2 años tras baja | Anonimizar → Eliminar |
| `SituationReport` | 5 años | 10 años | 20 años | Archivar (obligatorio) |
| `OwnUnit` | Mientras activo | + 1 año | Indefinido | Revisar anualmente |
| `CriticalAsset` | Mientras activo | + 2 años | Indefinido | Revisar anualmente |
| `Geofence` | 1 año | 3 años | 5 años | Eliminar |
| Backups | 30 días (actual) | 90 días | 365 días | Eliminar |
| Logs de aplicación | 7 días | 30 días | 90 días | Rotar/Eliminar |

### 4.3 Implementación Propuesta

```python
# Configuración de retención por tipo de dato
DATA_RETENTION_CONFIG = {
    "events": {
        "retention_days": 1095,       # 3 años
        "archive_after_days": 1095,   # Archivar a los 3 años
        "delete_after_days": 1825,    # Eliminar a los 5 años
        "classification": "CONFIDENCIAL",
    },
    "raw_items": {
        "retention_days": 365,        # 1 año
        "archive_after_days": None,   # No se archiva
        "delete_after_days": 730,     # Eliminar a los 2 años
        "classification": "INTERNO",
    },
    "incidents": {
        "retention_days": 3650,       # 10 años
        "archive_after_days": 3650,
        "delete_after_days": 7300,    # 20 años
        "classification": "SECRETO",
        "legal_hold": True,           # No eliminar sin revisión legal
    },
    "audit_logs": {
        "retention_days": 1825,       # 5 años
        "archive_after_days": 1825,
        "delete_after_days": 3650,
        "classification": "CONFIDENCIAL",
        "immutable": True,            # No permite DELETE
    },
    "users": {
        "retention_days": None,       # Mientras activo
        "post_deactivation_days": 365,
        "classification": "CONFIDENCIAL",
        "anonymize_on_delete": True,
    },
    "situation_reports": {
        "retention_days": 3650,       # 10 años
        "archive_after_days": 3650,
        "delete_after_days": 7300,
        "classification": "SECRETO",
        "legal_hold": True,
    },
    "critical_assets": {
        "retention_days": None,       # Mientras activo
        "post_deactivation_days": 730,
        "classification": "SECRETO",
        "legal_hold": True,
    },
}
```

---

## 5. Ciclo de Vida de los Datos

### 5.1 Flujo General

```
┌──────────┐    ┌───────────┐    ┌───────────┐    ┌───────────┐
│CREACIÓN  │───▶│ ALMACENAM.│───▶│  USO      │───▶│ARCHIVO    │
│          │    │           │    │           │    │           │
│Ingestión │    │PostgreSQL │    │Consultas  │    │Cold store │
│API CRUD  │    │Redis cache│    │Análisis   │    │Backup     │
│          │    │Kafka      │    │Reportes   │    │           │
└──────────┘    └───────────┘    └───────────┘    └─────┬─────┘
                                                        │
                                                        ▼
                                                 ┌───────────┐
                                                 │ELIMINACIÓN│
                                                 │           │
                                                 │Anonimizar │
                                                 │o Borrar   │
                                                 └───────────┘
```

### 5.2 Estados del Ciclo de Vida

| Estado | Descripción | Acciones Permitidas |
|---|---|---|
| **ACTIVO** | Datos en uso operacional | CRUD completo |
| **ARCHIVADO** | Datos fuera de uso pero retenidos | Solo lectura |
| **ANONIMIZADO** | Datos con identificadores removidos | Solo lectura |
| **ELIMINADO** | Datos marcados para eliminación | Ninguna (papelera 30 días) |
| **EN_RETENCION** | Datos en período de retención post-eliminación | Solo lectura (recuperable) |

### 5.3 Transiciones de Estado

| Transición | Trigger | Automático | Requiere Aprobación |
|---|---|---|---|
| ACTIVO → ARCHIVADO | Vencimiento de retención | Sí | No |
| ACTIVO → ANONIMIZADO | Baja de usuario / solicitud ARCO | Sí/No | Sí (para usuarios) |
| ARCHIVADO → ELIMINADO | Vencimiento de retención extendida | Sí | Revisión legal si SECRETO |
| ELIMINADO → EN_RETENCION | Borrado suave | Sí | No |
| EN_RETENCION → ELIMINADO | Vencimiento papelera (30 días) | Sí | No |
| Cualquier → EN_RETENCION | Legal hold / litigio | Manual | Sí (Legal) |

---

## 6. Exportación de Datos

### 6.1 Endpoints de Exportación Actuales

| Endpoint | Formato | Acceso | Auditoría |
|---|---|---|---|
| `GET /admin/export/events` | JSON/CSV | Admin | AuditLog |
| `GET /admin/export/alerts` | JSON/CSV | Admin | AuditLog |
| `GET /admin/export/incidents` | JSON/CSV | Admin | AuditLog |
| `GET /admin/export/audit-logs` | JSON/CSV | Admin | AuditLog |

### 6.2 Controles de Exportación

| Control | Estado Actual | Estado Propuesto |
|---|---|---|
| Autenticación requerida | Sí (admin) | Sí (admin) |
| Registro en AuditLog | Sí | Sí |
| Límite de registros por exportación | No verificado | 10,000 registros |
| Formatos soportados | JSON, CSV | JSON, CSV, PDF |
| Filtrado por fecha | Pendiente verificación | Requerido |
| Filtrado por clasificación | No implementado | Implementar |
| Watermark en exportaciones | No implementado | Implementar |
| Notificación al admin | No implementada | Implementar |

### 6.3 Flujo de Exportación Propuesto

```
┌──────────┐     ┌───────────┐     ┌───────────┐     ┌───────────┐
│ Solicitud│────▶│ Validación│────▶│Generación │────▶│ Entrega   │
│ export   │     │ RBAC +    │     │ archivo   │     │ + auditoría│
│          │     │ filtros   │     │           │     │           │
└──────────┘     └───────────┘     └───────────┘     └───────────┘
                       │                                     │
                       ▼                                     ▼
                ┌─────────────┐                      ┌─────────────┐
                │ AuditLog    │                      │ AuditLog    │
                │ (solicitud) │                      │ (entrega)   │
                └─────────────┘                      └─────────────┘
```

### 6.4 Restricciones de Exportación por Clasificación

| Clasificación | Exportación Permitida | Condiciones |
|---|---|---|
| PÚBLICO | Sin restricción | Ninguna |
| INTERNO | Con autenticación | Registro en AuditLog |
| CONFIDENCIAL | Solo analyst+ | Aprobación + AuditLog + watermark |
| SECRETO | Solo admin | Aprobación doble + AuditLog + watermark + notificación |

---

## 7. Trazabilidad y Auditoría

### 7.1 Mecanismos Actuales

| Mecanismo | Implementación | Alcance |
|---|---|---|
| `correlation_id` | UUID en AuditLog | Vincula operaciones relacionadas |
| `outcome` | Éxito/fallo en AuditLog | Resultado de cada operación |
| `timestamp` | DateTime con timezone | Momento exacto de cada operación |
| Pipeline trace_id | UUID en Kafka headers | Trazabilidad end-to-end del pipeline |
| Logging estructurado | JSON con trace_id | Correlación cross-componentes |

### 7.2 Cobertura de Auditoría

| Operación | Auditado | Observaciones |
|---|---|---|
| Login/logout | Pendiente verificación | Debe registrarse |
| CRUD de eventos | Sí | correlation_id disponible |
| CRUD de incidentes | Sí | correlation_id disponible |
| Exportación de datos | Sí | Admin endpoints |
| Cambios de configuración | Pendiente verificación | Debe registrarse |
| Gestión de usuarios | Pendiente verificación | Debe registrarse |
| Acceso a datos SECRETO | No verificado | **Requerido** |

### 7.3 Propiedades del AuditLog

| Propiedad | Estado Actual | Estado Requerido |
|---|---|---|
| Inmutabilidad | **No garantizada** | Append-only, sin UPDATE/DELETE |
| Integridad | Sin checksum | SHA-256 por registro |
| Disponibilidad | En PostgreSQL principal | Replica independiente o SIEM |
| Retención | Configurable | Por clasificación de dato |
| Búsqueda | Por correlation_id | Por usuario, fecha, acción, resultado |

---

## 8. Anonimización y Seudonimización

### 8.1 Estado Actual

| Función | Estado |
|---|---|
| Anonimización de datos de prueba | No implementada |
| Seudonimización de usuarios en reportes | No implementada |
| Enmascaramiento en logs | No implementado |
| Anonimización para exportación pública | No implementada |

### 8.2 Estrategia de Anonimización Propuesta

| Escenario | Método | Ejemplo |
|---|---|---|
| Datos de prueba | Anonimización completa | `juan@demo.com` → `user_001@anon.local` |
| Reportes públicos | Seudonimización | `Incidente en Miraflores` → `Incidente en Zona_3` |
| Logs de auditoría | Enmascaramiento | `admin@fuerza.mil.pe` → `a***@****.pe` |
| Exportación para investigación | K-anonimidad | Suprimir campos identificadores individuales |

### 8.3 Métodos de Anonimización

| Método | Uso | Ejemplo |
|---|---|---|
| **Supresión** | Eliminar campo completo | Eliminar email en reporte |
| **Generalización** | Reducir precisión | `2026-07-19 14:32:15` → `2026-07` |
| **Enmascaramiento** | Ocultar parcialmente | `9876****` |
| **Perturbación** | Añadir ruido | `risk_score: 0.85` → `risk_score: 0.8-0.9` |
| **Seudonimización** | Reemplazar identificador | `UUID: abc-123` → `ID: ANON_001` |

---

## 9. Cumplimiento Normativo

### 9.1 Ley N° 29733 — Protección de Datos Personales (Perú)

#### 9.1.1 Ámbito de Aplicación

La ley se aplica a datos personales, es decir, toda información sobre persona natural identificada o identificable. En OSINT Intel, esto aplica principalmente a:

| Dato | ¿Es dato personal? | Acción Requerida |
|---|---|---|
| Email de usuarios | **Sí** | Protección + consentimiento |
| Nombres de usuarios | **Sí** (si se almacenan) | Protección + consentimiento |
| IP de conexiones | **Sí** | Registro + retención limitada |
| Eventos de inteligencia | **Depende** | Evaluar caso por caso |
| Incidentes de seguridad | **Sí** (si contienen datos de personas) | Protección reforzada |
| Ubicaciones (geofences) | No (son datos geográficos) | Protección por clasificación |
| Logs de auditoría | **Sí** (contienen user_id) | Retención limitada |

#### 9.1.2 Principios de la Ley

| Principio | Descripción | Estado en OSINT Intel |
|---|---|---|
| Legalidad | Tratamiento con base legal | **No documentado** |
| Consentimiento | Informado y expreso | **No implementado** |
| Finalidad | Uso para fin específico | **No documentado** |
| Libertad | Acceso voluntario | No aplica (sistema interno) |
| Veracidad | Datos exactos y actualizados | Parcial (CRUD disponible) |
| Seguridad | Medidas técnicas y organizativas | Parcial (JWT + RBAC) |
| Confidencialidad | Reserva sobre datos | Parcial (RBAC) |
| Disponibilidad | Acceso cuando se requiera | Parcial (sin SLA formal) |

#### 9.1.3 Derechos ARCO

| Derecho | Descripción | Implementación Requerida |
|---|---|---|
| **A**cceso | Conocer qué datos se tienen | `GET /api/v1/users/me/data` |
| **R**ectificación | Corregir datos inexactos | `PUT /api/v1/users/me` |
| **C**ancelación | Eliminar datos personales | `DELETE /api/v1/users/me` (anonymize) |
| **O**posición | Oponerse al tratamiento | Marcar usuario como "inactivo" + suspender tratamiento |

### 9.2 Evaluación de Impacto de Protección de Datos (EIPD)

| Pregunta | Respuesta | Riesgo |
|---|---|---|
| ¿Se trata datos sensibles (salud, política, etc.)? | Sí — datos de seguridad | **Alto** |
| ¿Se realizan decisiones automatizadas? | Sí — risk scoring | **Alto** |
| ¿Se transfieren datos internacionales? | No (por diseño) | Bajo |
| ¿Se comparten datos con terceros? | No (por diseño) | Bajo |
| ¿Se usa para vigilancia masiva? | No (fuentes abiertas) | Medio |
| ¿Hay menores de edad involucrados? | No (usuarios son profesionales) | Bajo |

### 9.3 Otras Normativas Aplicables

| Normativa | Aplicabilidad | Acción |
|---|---|---|
| Ley N° 29733 (Protección de Datos Personales) | **Directa** | Implementar ARCO + EIPD |
| Ley N° 30287 (Ciberseguridad) | **Directa** | Medidas de seguridad obligatorias |
| Ley N° 30364 (Lucha contra la corrupción) | Indirecta | Auditoría de accesos |
| ISO 27001 (Gestión de seguridad) | Referencial | Evaluar alineación |
| NIST CSF | Referencial | Framework de referencia |

---

## 10. Recomendaciones

### 10.1 Corto Plazo (0-30 días)

| # | Recomendación | Prioridad | Esfuerzo |
|---|---|---|---|
| 1 | Documentar base legal para tratamiento de datos en OSINT Intel | **Crítica** | Medio |
| 2 | Clasificar formalmente todos los tipos de dato según 4 niveles | **Alta** | Bajo |
| 3 | Implementar inmutabilidad en AuditLog (append-only) | **Alta** | Medio |
| 4 | Agregar filtros de retención por tipo de dato en scripts de limpieza | **Alta** | Bajo |
| 5 | Auditar endpoints de exportación para asegurar registro completo | Media | Bajo |

### 10.2 Mediano Plazo (30-90 días)

| # | Recomendación | Prioridad | Esfuerzo |
|---|---|---|---|
| 6 | Implementar endpoints ARCO (acceso, rectificación, cancelación, oposición) | **Crítica** | Alto |
| 7 | Crear endpoint de exportación de datos personales (portabilidad) | **Alta** | Medio |
| 8 | Implementar anonimización para datos de usuario en exportaciones | **Alta** | Medio |
| 9 | Agregar watermark a exportaciones CONFIDENCIAL/SECRETO | Media | Bajo |
| 10 | Implementar enmascaramiento de PII en logs | Media | Medio |

### 10.3 Largo Plazo (90+ días)

| # | Recomendación | Prioridad | Esfuerzo |
|---|---|---|---|
| 11 | Realizar EIPD formal conforme a Ley 29733 | **Alta** | Alto |
| 12 | Implementar sistema de gestión de consentimiento | **Alta** | Alto |
| 13 | Evaluar certificación ISO 27001 | Media | Alto |
| 14 | Implementar data catalog con metadatos de clasificación | Media | Alto |
| 15 | Crear comité de gobernanza de datos | **Alta** | Organizacional |
| 16 | Implementar lifecycle management automatizado | Media | Alto |

---

## 11. Matriz de Responsabilidades (RACI)

| Actividad | Admin | Analyst | Viewer | DPO | Legal |
|---|---|---|---|---|---|
| Clasificación de datos | A | R | I | C | C |
| Políticas de retención | A | C | I | R | C |
| Exportación de datos | R/A | C | - | I | C |
| Respuesta solicitudes ARCO | A | - | - | R | C |
| Evaluación de impacto (EIPD) | C | C | - | R/A | C |
| Auditoría de accesos | R/A | I | I | C | C |
| Gestión de incidentes de datos | R/A | C | I | R | C |
| Capacitación en protección de datos | A | R | R | C | C |

*R=Responsable, A=Aprobador, C=Consultado, I=Informado*

---

## 12. Plan de Acción Resumido

```
Fase 1 (0-30 días)              Fase 2 (30-90 días)            Fase 3 (90+ días)
─────────────────              ──────────────────              ──────────────────
Documentar base legal     →    Implementar ARCO          →    EIPD formal
Clasificar datos          →    Portabilidad de datos     →    Certificación ISO 27001
Inmutabilidad AuditLog    →    Anonimización en exports  →    Data catalog
Filtros de retención      →    Watermark en exports      →    Lifecycle automatizado
Auditar exports           →    Enmascaramiento en logs   →    Comité de gobernanza
```

---

## 13. Conclusión

La plataforma OSINT Intel maneja 10 tipos de datos con sensibilidades que van desde INTERNO hasta SECRETO. El sistema actual cuenta con mecanismos básicos de protección (JWT, RBAC, audit logging) pero carece de:

1. **Clasificación formal de datos** — No existe definición explícita de niveles de sensibilidad.
2. **Retención por tipo de dato** — Solo se configura retención global de backups (30 días).
3. **Derechos ARCO** — No se implementan los derechos de acceso, rectificación, cancelación u oposición.
4. **Anonimización** — No se enmascaran datos sensibles en exports ni logs.
5. **EIPD** — No se ha realizado Evaluación de Impacto de Protección de Datos conforme a Ley 29733.

La implementación del plan propuesto en 3 fases permitirá alcanzar un nivel de gobernanza de datos adecuado para un sistema de inteligencia operando en el contexto peruano, con cumplimiento de la Ley N° 29733 y la Ley N° 30287 de ciberseguridad.
