# Auditoría de Confidencialidad — OSINT Intel

**Fecha:** 2026-07-19
**Versión del sistema:** OSINT Intel v1.0
**Alcance:** Autenticación, autorización, protección de datos, cifrado, trazabilidad de acceso
**Clasificación:** CONFIDENCIAL — Uso interno

---

## 1. Resumen Ejecutivo

Esta auditoría evalúa los controles de confidencialidad implementados en OSINT Intel, incluyendo autenticación JWT, control de acceso basado en roles, configuración CORS, manejo de secretos y protección de datos en tránsito y en reposo. El sistema implementa controles básicos adecuados para fase piloto pero presenta brechas significativas en cifrado en reposo, cifrado en tránsito dentro de la aplicación, protección a nivel de campo y sanitización de logs.

| Métrica | Estado |
|---|---|
| Autenticación JWT (HS256) | Implementado |
| RBAC (admin/analyst/viewer) | Implementado |
| CORS configurable | Implementado |
| Secrets en variables de entorno | Implementado |
| TLS en tránsito (aplicación) | **No implementado** |
| Cifrado en reposo (PostgreSQL) | **No implementado** |
| Cifrado a nivel de campo (PII) | **No implementado** |
| Sanitización de logs | **No implementada** |

---

## 2. Autenticación — JWT

### 2.1 Implementación Actual

| Característica | Valor |
|---|---|
| Algoritmo | HS256 (HMAC-SHA256) |
| Emisión | Al momento de login |
| Validación | En cada endpoint protegido |
| Claims estándar | `sub`, `exp`, `role`, `iat` |
| Refresh tokens | Pendiente verificación |
| Rotación de secrets | No implementada |

### 2.2 Evaluación de Seguridad JWT

| Criterio | Estado | Riesgo | Observación |
|---|---|---|---|
| Algoritmo HS256 | Implementado | Bajo | Adecuado para fase piloto |
| Expiración de tokens | Implementado | Bajo | Debe configurarse corto (15-30 min) |
| Revocación de tokens | **No implementada** | **Medio** | Sin blacklist en Redis |
| Firma con secret fuerte | Pendiente verificación | **Medio** | Debe usar ≥256 bits aleatorios |
| Validación de `alg` header | Pendiente verificación | **Alto** | Debe forzar HS256 |
| Almacenamiento en cliente | Pendiente verificación | **Medio** | httpOnly cookie vs. localStorage |
| Rotación de secrets | No implementada | **Medio** | Sin rotación programada |

### 2.3 Flujo de Autenticación

```
┌──────────┐      ┌──────────┐      ┌──────────────┐      ┌────────────┐
│  Login   │─────▶│  FastAPI  │─────▶│  Validación  │─────▶│ JWT Token  │
│ (cred.)  │      │  /auth    │      │  User + Pass │      │ (HS256)    │
└──────────┘      └──────────┘      └──────────────┘      └────────────┘
                                                                       │
                                          ┌────────────────────────────┘
                                          ▼
                                   ┌──────────────┐
                                   │  Petición    │
                                   │  API proteg. │
                                   └──────┬───────┘
                                          │
                                          ▼
                                   ┌──────────────┐
                                   │  Middleware   │
                                   │  JWT Verify  │
                                   │  + RBAC      │
                                   └──────────────┘
```

### 2.4 Hallazgos

| ID | Hallazgo | Severidad |
|---|---|---|
| C-001 | Sin revocación de tokens (blacklist) | **Alta** |
| C-002 | Sin rotación programada de JWT secret | Media |
| C-003 | Almacenamiento de token en cliente no verificado | Media |

### 2.5 Recomendaciones

| Prioridad | Acción | Esfuerzo |
|---|---|---|
| Alta | Implementar blacklist de tokens revocados en Redis | Medio |
| Alta | Forzar validación de `alg` header — solo permitir HS256 | Bajo |
| Media | Implementar rotación automática de JWT secret con dual-key | Medio |
| Media | Almacenar tokens en httpOnly, secure, SameSite cookies | Bajo |
| Baja | Evaluar migración a RS256 (asimétrica) para mayor seguridad | Alto |

---

## 3. Control de Acceso — RBAC

### 3.1 Roles Definidos

| Rol | Permisos | Nivel |
|---|---|---|
| `admin` | Acceso total: CRUD, gestión de usuarios, admin endpoints | Máximo |
| `analyst` | Lectura/escritura de eventos, alertas, incidentes, reportes | Medio |
| `viewer` | Solo lectura de eventos, alertas, reportes | Mínimo |

### 3.2 Endpoints y Acceso por Rol

| Endpoint | admin | analyst | viewer |
|---|---|---|---|
| `GET /api/v1/events` | ✅ | ✅ | ✅ |
| `POST /api/v1/events` | ✅ | ✅ | ❌ |
| `GET /api/v1/alerts` | ✅ | ✅ | ✅ |
| `PUT /api/v1/alerts/{id}` | ✅ | ✅ | ❌ |
| `GET /api/v1/incidents` | ✅ | ✅ | ✅ |
| `POST /api/v1/incidents` | ✅ | ✅ | ❌ |
| `GET /api/v1/reports` | ✅ | ✅ | ✅ |
| `POST /api/v1/reports` | ✅ | ✅ | ❌ |
| `GET /admin/stats` | ✅ | ❌ | ❌ |
| `GET /admin/pipeline-status` | ✅ | ❌ | ❌ |
| `GET /admin/audit/recent` | ✅ | ❌ | ❌ |
| `POST /admin/users` | ✅ | ❌ | ❌ |
| `GET /admin/export/*` | ✅ | ❌ | ❌ |

### 3.3 Evaluación

| Criterio | Estado | Observación |
|---|---|---|
| Separación de roles | Implementada | 3 niveles claros |
| Validación por endpoint | Implementada | Decoradores/middleware |
| Validación por recurso | **No implementada** | Un analyst puede ver todos los eventos |
| Auditar intentos fallidos | Pendiente verificación | Debe registrarse en AuditLog |
| Límite de intentos de login | Pendiente verificación | Rate limiting activo pero endpoint específico no verificado |

### 3.4 Hallazgos

| ID | Hallazgo | Severidad |
|---|---|---|
| C-004 | Sin control de acceso a nivel de recurso (resource-level) | Media |
| C-005 | Endpoints admin sin rate limiting específico | Media |
| C-006 | Sin registro de intentos de autenticación fallidos | Media |

### 3.5 Recomendaciones

| Prioridad | Acción | Esfuerzo |
|---|---|---|
| Media | Implementar resource-level permissions para datos sensibles | Alto |
| Media | Agregar rate limiting específico para `/auth/login` (5 intentos/min) | Bajo |
| Media | Registrar todos los intentos fallidos de login en AuditLog | Bajo |
| Baja | Implementar MFA para cuentas admin | Medio |

---

## 4. CORS (Cross-Origin Resource Sharing)

### 4.1 Implementación Actual

| Parámetro | Configuración |
|---|---|
| `allow_origins` | Configurable vía variable de entorno |
| `allow_methods` | Configurable |
| `allow_headers` | Configurable |
| `allow_credentials` | Configurable |

### 4.2 Evaluación

| Criterio | Estado | Observación |
|---|---|---|
| Orígenes configurables | Implementado | Variable de entorno |
| Wildcards en producción | **Riesgo** | Debe restringirse estrictamente |
| Headers sensibles | Pendiente verificación | `Authorization` debe permitirse |

### 4.3 Hallazgos

- **C-007:** Si CORS permite `*` en producción, cualquier sitio puede hacer peticiones autenticadas.
- **C-008:** No hay validación de que CORS esté configurado correctamente en el arranque.

### 4.4 Recomendaciones

| Prioridad | Acción | Esfuerzo |
|---|---|---|
| Alta | Prohibir `allow_origins=["*"]` en configuración de producción | Bajo |
| Media | Validar CORS en startup — abortar si hay wildcard en producción | Bajo |
| Media | Documentar orígenes permitidos por entorno | Bajo |

---

## 5. Gestión de Secretos

### 5.1 Implementación Actual

| Secreto | Ubicación | Método |
|---|---|---|
| `DATABASE_URL` | `.env` | Variable de entorno |
| `REDIS_URL` | `.env` | Variable de entorno |
| `JWT_SECRET` | `.env` | Variable de entorno |
| `KAFKA_BOOTSTRAP` | `.env` | Variable de entorno |
| `SECRET_KEY` | `.env` | Variable de entorno |

### 5.2 Evaluación

| Criterio | Estado | Observación |
|---|---|---|
| Variables de entorno | Implementado | `.env` file |
| `.env` en `.gitignore` | Pendiente verificación | Crítico para no exponer |
| Secrets en código fuente | **No verificado** | Debe auditar con bandit/gitleaks |
| Rotación de secretos | No implementada | Sin proceso formal |
| Gestión de secretos externa | No implementada | Vault, AWS Secrets Manager, etc. |
| Validación de secrets en startup | Parcial | Production validation activa |

### 5.3 Hallazgos

| ID | Hallazgo | Severidad |
|---|---|---|
| C-009 | Sin gestión de secretos externa (Vault, etc.) | Media |
| C-010 | Sin rotación programada de secrets | Media |
| C-011 | No se verifica ausencia de secrets en repositorio | **Alta** |

### 5.4 Recomendaciones

| Prioridad | Acción | Esfuerzo |
|---|---|---|
| Alta | Integrar gitleaks o detect-secrets en CI/CD | Bajo |
| Alta | Auditar historial de git para secretos expuestos | Bajo |
| Media | Evaluar migración a HashiCorp Vault o similar | Alto |
| Media | Implementar rotación programada de JWT_SECRET y DATABASE_URL | Medio |
| Baja | Usar Docker secrets o Kubernetes secrets en vez de `.env` | Medio |

---

## 6. Protección de Datos en Tránsito

### 6.1 Estado Actual

| Componente | TLS/HTTPS | Observación |
|---|---|---|
| Frontend → FastAPI | **No configurado** | Sin TLS termination en la app |
| FastAPI → PostgreSQL | **No configurado** | Sin `sslmode=require` |
| FastAPI → Redis | **No configurado** | Sin TLS para Redis |
| FastAPI → Kafka | **No configurado** | Sin SASL/SSL para Kafka |
| Navegador → Frontend | Deploys de producc. | CDN o reverse proxy |

### 6.2 Evaluación

| Criterio | Estado | Riesgo |
|---|---|---|
| TLS end-to-end | **No implementado** | **Alto** |
| Certificate pinning | No implementado | Medio |
| HSTS | No implementado | Medio |
| Perfect Forward Secrecy | No verificado | Medio |

### 6.3 Hallazgos

| ID | Hallazgo | Severidad |
|---|---|---|
| C-012 | Sin TLS configurado en la aplicación | **Crítica** |
| C-013 | Comunicación con PostgreSQL sin cifrar | **Alta** |
| C-014 | Comunicación con Redis sin cifrar | **Alta** |
| C-015 | Comunicación con Kafka sin cifrar | **Alta** |

### 6.4 Recomendaciones

| Prioridad | Acción | Esfuerzo |
|---|---|---|
| **Crítica** | Configurar TLS termination en reverse proxy (nginx/traefik) | Medio |
| **Crítica** | Habilitar `sslmode=require` en DATABASE_URL | Bajo |
| Alta | Habilitar TLS en Redis (`tls-port`, certificados) | Medio |
| Alta | Habilitar SASL/SSL en Kafka listeners | Medio |
| Media | Agregar HSTS header en respuestas | Bajo |
| Media | Implementar certificate pinning para comunicaciones internas | Alto |

---

## 7. Protección de Datos en Reposo

### 7.1 Estado Actual

| Componente | Cifrado en Reposo | Observación |
|---|---|---|
| PostgreSQL | **No implementado** | Sin pgcrypto ni cifrado de disco |
| Redis | **No implementado** | Sin cifrado de datos en memoria |
| Kafka | **No implementado** | Sin cifrado de topics |
| Archivos de backup | **No implementado** | `backup.sh` usa gzip sin cifrado |
| Logs en disco | **No implementados** | Logs estructurados en archivos |

### 7.2 Evaluación

| Criterio | Estado | Riesgo |
|---|---|---|
| Cifrado de base de datos | No implementado | **Alta** |
| Cifrado de backups | No implementado | **Alta** |
| Cifrado de logs | No implementado | Media |
| Cifrado de archivos temporales | No implementado | Media |

### 7.3 Hallazgos

| ID | Hallazgo | Severidad |
|---|---|---|
| C-016 | PostgreSQL sin cifrado en reposo | **Alta** |
| C-017 | Backups sin cifrar (`backup.sh` solo usa gzip) | **Alta** |
| C-018 | Redis sin cifrado de datos almacenados | Media |
| C-019 | Logs sin cifrar en disco | Media |

### 7.4 Recomendaciones

| Prioridad | Acción | Esfuerzo |
|---|---|---|
| **Crítica** | Cifrar backups con GPG/AES-256 en `backup.sh` | Bajo |
| Alta | Habilitar pgcrypto para cifrado a nivel de columna en campos sensibles | Medio |
| Alta | Habilitar cifrado de disco para directorio de PostgreSQL (LUKS/dm-crypt) | Medio |
| Media | Cifrar datos en Redis con `requirepass` y TLS | Medio |
| Media | Cifrar archivos de log con rotación automática | Bajo |

---

## 8. Cifrado a Nivel de Campo (PII)

### 8.1 Estado Actual

El sistema almacena datos de usuarios (email, nombre) y datos operacionales (eventos, incidentes) sin cifrado a nivel de campo.

| Modelo | Campos Sensibles | Cifrado |
|---|---|---|
| `User` | email, hashed_password | Password hasheado, email en texto plano |
| `Event` | title, summary, location | Texto plano |
| `Incident` | description, location | Texto plano |
| `AuditLog` | details | Texto plano |
| `RawItem` | content, source | Texto plano |
| `CriticalAsset` | name, description, location | Texto plano |

### 8.2 Hallazgos

| ID | Hallazgo | Severidad |
|---|---|---|
| C-020 | Email de usuarios sin cifrar | Media |
| C-021 | Ubicaciones de activos críticos en texto plano | **Alta** |
| C-022 | Contenido de incidentes sin cifrar | Media |
| C-023 | Sin framework de cifrado a nivel de campo | Media |

### 8.3 Recomendaciones

| Prioridad | Acción | Esfuerzo |
|---|---|---|
| Alta | Implementar cifrado con pgcrypto para ubicaciones de `CriticalAsset` | Medio |
| Media | Cifrar email de usuarios con pgcrypto + key management | Medio |
| Media | Cifrar contenido sensible de `RawItem` con AES-256 | Medio |
| Baja | Evaluar vault-based encryption para todos los campos PII | Alto |

### 8.4 Ejemplo de Implementación

```sql
-- Habilitar pgcrypto
CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- Cifrar campo con pgcrypto
ALTER TABLE critical_assets
  ADD COLUMN location_encrypted bytea;

UPDATE critical_assets
  SET location_encrypted = pgp_sym_encrypt(
    location,
    current_setting('app.encryption_key')
  );
```

---

## 9. Sanitización de Logs

### 9.1 Estado Actual

El sistema usa logging estructurado en JSON. Los logs incluyen información de requests y responses.

### 9.2 Evaluación

| Criterio | Estado | Observación |
|---|---|---|
| Logging estructurado JSON | Implementado | Correcto |
| Sanitización de datos sensibles | **No implementada** | Logs pueden contener tokens, emails |
| Redacción automática | **No implementada** | Sin filtro de PII en logs |
| Niveles de log | Configurables | DEBUG, INFO, WARNING, ERROR |
| Retención de logs | Configurable | BACKUP_RETENTION_DAYS=30 |

### 9.3 Hallazgos

| ID | Hallazgo | Severidad |
|---|---|---|
| C-024 | Tokens JWT pueden aparecer en logs de error | Media |
| C-025 | Emails y datos de usuarios pueden filtrarse en logs | Media |
| C-026 | Sin mecanismo de redacción automática de PII en logs | Media |

### 9.4 Recomendaciones

| Prioridad | Acción | Esfuerzo |
|---|---|---|
| Media | Implementar filtro de sanitización en logging middleware | Medio |
| Media | Redactar automáticamente: tokens, emails, passwords, ubicaciones | Medio |
| Baja | Agregar campo `sanitized` al contexto de log para datos sensibles | Bajo |

### 9.5 Ejemplo de Filtro

```python
import re

SENSITIVE_PATTERNS = {
    "jwt_token": re.compile(r'eyJ[A-Za-z0-9_-]+\.eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+'),
    "email": re.compile(r'[\w.-]+@[\w.-]+\.\w+'),
    "password": re.compile(r'password["\s:=]+\S+', re.IGNORECASE),
}

def sanitize_log_entry(data: dict) -> dict:
    """Redacta datos sensibles antes de escribir al log."""
    sanitized = {}
    for key, value in data.items():
        if isinstance(value, str):
            for pattern_name, pattern in SENSITIVE_PATTERNS.items():
                value = pattern.sub(f'[REDACTED_{pattern_name.upper()}]', value)
        sanitized[key] = value
    return sanitized
```

---

## 10. Cumplimiento Normativo — Ley de Protección de Datos Personales (Ley N° 29733)

### 10.1 Requisitos Clave de la Ley Peruana

| Requisito | Estado en OSINT Intel |
|---|---|
| Consentimiento para tratamiento | **No implementado** |
| Derecho de acceso | **No implementado** |
| Derecho de rectificación | **No implementado** |
| Derecho de supresión | **No implementado** |
| Limitación de finalidad | **No documentado** |
| Seguridad de los datos | Parcial (JWT + RBAC) |
| Notificación de brechas | **No implementado** |
| Encargado de protección de datos | **No designado** |

### 10.2 Evaluación de Cumplimiento

| Requisito | Estado | Prioridad |
|---|---|---|
| Consentimiento informado | No implementado | Alta |
| Derechos ARCO (Acceso, Rectificación, Cancelación, Oposición) | No implementado | **Crítica** |
| Registro de tratamientos | No implementado | Alta |
| Política de retención de datos | Parcial (BACKUP_RETENTION_DAYS) | Media |
| Evaluación de impacto | No realizada | Alta |
| Brecha de seguridad - notificación | No implementado | **Crítica** |

### 10.3 Recomendaciones

| Prioridad | Acción | Esfuerzo |
|---|---|---|
| **Crítica** | Implementar endpoints para derechos ARCO (exportación, rectificación, eliminación) | Alto |
| **Crítica** | Definir y documentar base legal para tratamiento de datos | Medio |
| Alta | Crear registro de actividades de tratamiento | Medio |
| Alta | Implementar mecanismo de notificación de brechas de seguridad | Alto |
| Media | Designar responsable de protección de datos | Organizacional |
| Media | Realizar evaluación de impacto de protección de datos (EIPD) | Alto |

---

## 11. Resumen Consolidado de Hallazgos

| ID | Hallazgo | Severidad | Categoría |
|---|---|---|---|
| C-001 | Sin revocación de tokens JWT | **Alta** | Autenticación |
| C-002 | Sin rotación programada de JWT secret | Media | Autenticación |
| C-003 | Almacenamiento de token en cliente no verificado | Media | Autenticación |
| C-004 | Sin control de acceso a nivel de recurso | Media | Autorización |
| C-005 | Endpoints admin sin rate limiting específico | Media | Autorización |
| C-006 | Sin registro de intentos fallidos de login | Media | Autorización |
| C-007 | Riesgo de wildcard en CORS | **Alta** | CORS |
| C-008 | Sin validación de CORS en startup | Media | CORS |
| C-009 | Sin gestión de secretos externa | Media | Secretos |
| C-010 | Sin rotación programada de secrets | Media | Secretos |
| C-011 | Sin verificación de secrets en repositorio | **Alta** | Secretos |
| C-012 | Sin TLS en la aplicación | **Crítica** | Transmisión |
| C-013 | PostgreSQL sin cifrar en tránsito | **Alta** | Transmisión |
| C-014 | Redis sin cifrar en tránsito | **Alta** | Transmisión |
| C-015 | Kafka sin cifrar en tránsito | **Alta** | Transmisión |
| C-016 | PostgreSQL sin cifrado en reposo | **Alta** | Reposo |
| C-017 | Backups sin cifrar | **Alta** | Reposo |
| C-018 | Redis sin cifrado en reposo | Media | Reposo |
| C-019 | Logs sin cifrar en disco | Media | Reposo |
| C-020 | Email de usuarios sin cifrar | Media | PII |
| C-021 | Ubicaciones de activos críticos en texto plano | **Alta** | PII |
| C-022 | Contenido de incidentes sin cifrar | Media | PII |
| C-023 | Sin framework de cifrado a nivel de campo | Media | PII |
| C-024 | Tokens JWT en logs de error | Media | Logs |
| C-025 | Emails en logs | Media | Logs |
| C-026 | Sin redacción automática de PII en logs | Media | Logs |

---

## 12. Plan de Remediación

### Fase 1 — Corto Plazo (0-30 días) — Seguridad Básica

| # | Acción | Hallazgo | Esfuerzo |
|---|---|---|---|
| 1 | Cifrar backups con GPG en `backup.sh` | C-017 | Bajo |
| 2 | Habilitar `sslmode=require` en DATABASE_URL | C-013 | Bajo |
| 3 | Prohibir CORS wildcard en producción | C-007 | Bajo |
| 4 | Integrar gitleaks en CI/CD | C-011 | Bajo |
| 5 | Forzar validación `alg=HS256` en JWT | C-001 | Bajo |
| 6 | Rate limiting en `/auth/login` | C-006 | Bajo |

### Fase 2 — Mediano Plazo (30-90 días) — Seguridad Intermedia

| # | Acción | Hallazgo | Esfuerzo |
|---|---|---|---|
| 7 | Configurar TLS termination en reverse proxy | C-012 | Medio |
| 8 | Implementar blacklist de tokens en Redis | C-001 | Medio |
| 9 | Habilitar TLS en Redis | C-014 | Medio |
| 10 | Habilitar SASL/SSL en Kafka | C-015 | Medio |
| 11 | Implementar sanitización de logs | C-024/C-025/C-026 | Medio |
| 12 | Cifrar ubicaciones de CriticalAsset con pgcrypto | C-021 | Medio |
| 13 | Implementar endpoints ARCO | 10.3 | Alto |

### Fase 3 — Largo Plazo (90+ días) — Seguridad Avanzada

| # | Acción | Hallazgo | Esfuerzo |
|---|---|---|---|
| 14 | Evaluar HashiCorp Vault para secrets | C-009 | Alto |
| 15 | Implementar cifrado completo en reposo (dm-crypt) | C-016 | Alto |
| 16 | Implementar MFA para cuentas admin | 3.5 | Medio |
| 17 | Realizar EIPD conforme a Ley 29733 | 10.3 | Alto |
| 18 | Implementar notificación de brechas de seguridad | 10.3 | Alto |

---

## 13. Conclusión

La plataforma OSINT Intel implementa controles básicos de confidencialidad adecuados para fase piloto: JWT con HS256, RBAC con 3 roles, CORS configurable y secrets en variables de entorno. Sin embargo, presenta **3 hallazgos de severidad crítica/alta** que requieren atención inmediata:

1. **Sin TLS en la aplicación** — Todos los datos viajan en texto plano entre componentes.
2. **Backups sin cifrar** — La herramienta `backup.sh` solo comprime sin cifrar.
3. **Sin revocación de tokens** — Un token comprometido no puede ser invalidado.

La implementación del plan de remediación en 3 fases permitirá alcanzar un nivel de confidencialidad adecuado para manejo de datos de inteligencia en el contexto peruano, incluyendo cumplimiento con la Ley N° 29733 de Protección de Datos Personales.
