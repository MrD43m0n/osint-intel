# Auditoría de Seguridad — OSINT Intel

| Campo | Valor |
|-------|-------|
| **Alcance** | Backend (Python), Frontend (TS), Infraestructura (Docker), Dependencias |
| **Herramientas utilizadas** | bandit, pip-audit, revisión manual de código |
| **Fecha** | Julio 2026 |

---

## 1. Resumen ejecutivo de seguridad

| Categoría | Estado | Detalle |
|-----------|--------|---------|
| Autenticación | ✅ Sólida | JWT HS256, roles, rate limiting en login, validación en producción |
| Autorización | ✅ Sólida | RBAC con 3 niveles (admin > analyst > viewer) |
| Rate limiting | ✅ Implementado | Multi-nivel con fallback Redis→in-memory |
| Headers HTTP | ✅ Implementados | 7 headers de seguridad, CSP y HSTS en producción |
| Análisis estático | ✅ Limpio | bandit: 0 HIGH, 0 MEDIUM |
| Dependencias | ✅ Sin fixes pendientes | pip-audit: 0 vulnerabilidades corregibles |
| Integridad de datos | ✅ Implementada | SHA-256 content hash en eventos e ítems |
| Auditoría de acceso | ✅ Implementada | Logs de auth con correlation_id, IP, resultado |
| Validación de entrada | ✅ Implementada | Pydantic, restricción de uploads |
| Gestión de secretos | ⚠️ Básica | .env files, sin Vault ni rotación automática |
| Protección DDoS | ⚠️ Parcial | Rate limiting a nivel app, sin WAF |
| Testing de seguridad | ⚠️ Pendiente | No hay pentest formal |

---

## 2. Autenticación

### 2.1 JWT (JSON Web Tokens)

| Parámetro | Valor |
|-----------|-------|
| Algoritmo | HS256 (HMAC-SHA256) |
| Expiración token | Configurable (recomendado: 15-30 min) |
| Refresh tokens | Implementado |
| Secret storage | Archivo `.env` |

**Flujo de autenticación:**

```
POST /api/auth/login
  → Validación de credenciales (bcrypt)
  → Emisión de JWT con payload: {sub, role, exp}
  → Retorno: {access_token, token_type}

Request autenticado:
  → Header: Authorization: Bearer <jwt>
  → Verificación de firma HS256
  → Verificación de expiración
  → Extracción de role para autorización
```

### 2.2 Roles y autorización

| Rol | Nivel | Permisos |
|-----|-------|----------|
| `admin` | 3 | CRUD completo, gestión de usuarios, configuración, métricas |
| `analyst` | 2 | Lectura/escritura de eventos, alertas, SITREPs, COP |
| `viewer` | 1 | Solo lectura de dashboard, eventos, mapa |

### 2.3 Rate limiting en autenticación

| Endpoint | Límite | Ventana |
|----------|--------|---------|
| `/api/auth/login` | 5 intentos | 15 minutos |
| `/api/auth/register` | 3 registros | 1 hora |
| Endpoints generales | 100 requests | 1 minuto |
| `/api/eventos` (datos externos) | 20 requests | 1 minuto |

### 2.4 Validación en producción

El sistema **no arranca** sin estas variables configuradas:

```python
# Validación en core/config.py
JWT_SECRET: str          # Mínimo 32 caracteres
CORS_ORIGINS: list[str]  # No puede contener "*" en producción
ADMIN_USERNAME: str
ADMIN_PASSWORD: str      # Mínimo 8 caracteres
```

---

## 3. Rate limiting — Detalle técnico

### 3.1 Implementación

```python
# core/rate_limiter.py
# Estrategia: Ventana deslizante con contadores en Redis
# Fallback: Diccionario in-memory si Redis no está disponible

# Limites configurables por endpoint:
RATE_LIMITS = {
    "default":     {"requests": 100, "window": 60},      # 100 req/min
    "login":       {"requests": 5,   "window": 900},     # 5 req/15min
    "external":    {"requests": 20,  "window": 60},      # 20 req/min
    "register":    {"requests": 3,   "window": 3600},    # 3 req/hora
}
```

### 3.2 Comportamiento ante fallo de Redis

```
Redis disponible    → Rate limiting con contadores Redis (preciso)
Redis no disponible → Fallback a contadores in-memory (por proceso)
                    → Logging de warning
                    → Funcionalidad de rate limiting degradada pero operativa
```

---

## 4. Headers de seguridad HTTP

| Header | Valor | Propósito |
|--------|-------|-----------|
| `X-Content-Type-Options` | `nosniff` | Previene MIME sniffing |
| `X-Frame-Options` | `DENY` | Previene clickjacking |
| `X-XSS-Protection` | `1; mode=block` | Protección XSS en navegadores antiguos |
| `Referrer-Policy` | `strict-origin-when-cross-origin` | Control de información de referrer |
| `Permissions-Policy` | Restringido | Deshabilita APIs del navegador innecesarias |
| `Content-Security-Policy` | Configurado | Prevención de XSS/injection (solo producción) |
| `Strict-Transport-Security` | `max-age=31536000; includeSubDomains; preload` | Fuerza HTTPS, HSTS preload |

### 4.1 CSP (Content Security Policy)

Configurado únicamente en modo producción para evitar problemas en desarrollo:

```python
# En producción, CSP se configura con:
# - default-src 'self'
# - script-src 'self'
# - style-src 'self' 'unsafe-inline' (necesario para Tailwind)
# - img-src 'self' data: blob:
# - connect-src 'self' <API_URL>
# - frame-ancestors 'none'
```

---

## 5. Análisis de seguridad estático

### 5.1 Bandit

| Severidad | Hallazgos |
|-----------|-----------|
| HIGH | 0 |
| MEDIUM | 0 |
| LOW | N/A (no relevante para esta auditoría) |

**Resultado: No se encontraron vulnerabilidades de seguridad de severidad alta o media.**

### 5.2 pip-audit (dependencias)

| Estado | Paquetes |
|--------|----------|
| Vulnerabilidades corregibles | 0 |
| Sin fix disponible | ecdsa, h11, torch, setuptools |
| Skipped (no en PyPI) | Modelos spaCy (es_core_news_lg, etc.) |

**Detalle de paquetes sin fix:**

| Paquete | Vulnerabilidad conocida | Riesgo real | Acción |
|---------|------------------------|-------------|--------|
| `ecdsa` | Timing attack en firmas | Bajo (no se usan firmas ECDSA) | Monitorear |
| `h11` | HTTP/2 smuggling | Bajo (no se usa HTTP/2) | Monitorear |
| `torch` | Dependencias transitorias | Bajo (contexto ML, no expuesto) | Monitorear |
| `setuptools` | Path traversal en build | Bajo (solo en tiempo de build) | Actualizar en build |

---

## 6. Integridad de datos

### 6.1 Content Hash (SHA-256)

Cada evento e ítem crudo incluye un hash SHA-256 de su contenido para:

| Función | Descripción |
|---------|-------------|
| **Deduplicación** | Detectar ítems idénticos ingeridos múltiples veces |
| **Integridad** | Verificar que los datos no han sido modificados post-creación |
| **Auditoría** | Trazabilidad de cambios en el contenido |

```python
# utils/content_hash.py
def compute_content_hash(data: dict) -> str:
    """Genera SHA-256 del contenido serializado."""
    serialized = json.dumps(data, sort_keys=True, default=str)
    return hashlib.sha256(serialized.encode()).hexdigest()
```

**Aplicación:**
- `Event.content_hash` — hash del contenido del evento
- `RawItem.content_hash` — hash del ítem crudo original
- Comparación durante la ingestion para evitar duplicados

---

## 7. Auditoría de acceso (Audit Logging)

### 7.1 Operaciones registradas

| Evento | Datos capturados |
|--------|-----------------|
| Login exitoso | timestamp, user_id, IP, correlation_id |
| Login fallido | timestamp, IP, motivo, correlation_id |
| Registro de usuario | timestamp, nuevo_user_id, IP, correlation_id |
| Cambio de contraseña | timestamp, user_id, IP, correlation_id |
| Operación CRUD significativa | timestamp, user_id, operación, recurso, resultado |
| Error de autorización | timestamp, user_id, IP, recurso intentado, correlation_id |

### 7.2 Estructura del log

```json
{
  "timestamp": "2026-07-15T14:32:01.123Z",
  "level": "INFO",
  "event": "auth_login_success",
  "user_id": "usr_abc123",
  "ip": "192.168.1.100",
  "correlation_id": "req_uuid_456",
  "details": {
    "method": "POST",
    "path": "/api/auth/login",
    "user_agent": "Mozilla/5.0..."
  }
}
```

---

## 8. Validación de entrada

### 8.1 Pydantic models

Todas las entradas API son validadas con Pydantic v2:

| Endpoint | Modelo de entrada | Validaciones |
|----------|-------------------|-------------|
| `/api/auth/login` | `LoginRequest` | email formato, password min 8 chars |
| `/api/eventos` | `EventCreate` | campos requeridos, tipos, longitudes |
| `/api/noticias` | `NewsCreate` | URL válida, contenido no vacío |
| `/api/sitrep` | `SITREPCreate` | título, contenido, clasificación |
| `/api/cop/*` | Modelos COP | coordenadas, tipos enum |

### 8.2 Upload de archivos

- Tamaño máximo configurable
- Tipos MIME permitidos whitelist
- Almacenamiento temporal con limpieza automática

---

## 9. CORS (Cross-Origin Resource Sharing)

| Configuración | Valor |
|---------------|-------|
| Desarrollo | `["http://localhost:5173", "http://localhost:3000"]` |
| Producción | Configurable via `CORS_ORIGINS` |
| Restricción | No permite `*` en producción (validado al arrancar) |
| Methods permitidos | GET, POST, PUT, DELETE, OPTIONS |
| Headers permitidos | Authorization, Content-Type, X-Request-ID |
| Credentials | Permitidos (para cookies/headers de auth) |

---

## 10. Gestión de secretos

### 10.1 Estado actual

| Secreto | Ubicación | Protección |
|---------|-----------|------------|
| `JWT_SECRET` | `.env` | Archivo plano, permisos del sistema |
| `ADMIN_PASSWORD` | `.env` | Archivo plano, permisos del sistema |
| `DATABASE_URL` | `.env` | Archivo plano |
| `REDIS_URL` | `.env` | Archivo plano |
| `KAFKA_BOOTSTRAP` | `.env` | Archivo plano |
| API keys externas | `.env` | Archivo plano |

### 10.2 Validaciones implementadas

- `JWT_SECRET` debe tener mínimo 32 caracteres en producción
- `ADMIN_PASSWORD` debe tener mínimo 8 caracteres en producción
- El sistema rechaza arrancar sin estas variables en modo producción

### 10.3 Gaps identificados

| Gap | Riesgo | Recomendación |
|-----|--------|---------------|
| Sin rotación automática de secrets | Secretos estáticos expuestos indefinidamente | Implementar rotación periódica o Vault |
| Sin HashiCorp Vault | Sin gestión centralizada de secretos | Desplegar Vault o usar secretos managed |
| Sin auditoría de acceso a secretos | No se sabe quién leyó/modificó secretos | Vault ofrece audit log nativo |
| `.env` en repositorio | Riesgo de exposición accidental | Verificar .gitignore, usar gestión de secrets |

---

## 11. Seguridad de la base de datos

| Medida | Estado | Detalle |
|--------|--------|---------|
| Conexión SSL | Configurable | Via `DATABASE_URL` (sslmode=require) |
| Pool de conexiones | Implementado | pool_size=10, max_overflow=20, pool_pre_ping |
| Prepared statements | SQLAlchemy default | Protección parcial contra SQL injection |
| Migraciones | Configurado | Alembic para schema management |
| Backup encriptado | Pendiente | pg_dump sin encriptación por defecto |

---

## 12. Resumen de hallazgos

### 12.1 Hallazgos positivos

1. **0 vulnerabilidades críticas o altas** en análisis estático (bandit).
2. **Rate limiting multi-nivel** con fallback graceful.
3. **JWT con validación robusta** incluyendo verificación en producción.
4. **Headers de seguridad comprehensivos** incluyendo HSTS preload.
5. **Content hash SHA-256** para integridad de datos.
6. **Audit logging completo** con correlation_id en todas las operaciones de auth.
7. **Validación de entrada** con Pydantic en todos los endpoints.

### 12.2 Hallazgos a mejorar

| # | Hallazgo | Severidad | Esfuerzo | Prioridad |
|---|----------|-----------|----------|-----------|
| 1 | Secretos en archivos .env sin rotación | Media | Bajo | P2 |
| 2 | Sin WAF ni protección DDoS externa | Media | Medio | P2 |
| 3 | Sin pentest formal | Media | Alto | P2 |
| 4 | Sin CSP en desarrollo (solo producción) | Baja | Bajo | P3 |
| 5 | Dependencias sin fix disponible | Baja | N/A | Monitoreo |
| 6 | Sin encriptación de backups por defecto | Baja | Bajo | P3 |

---

## 13. Recomendaciones de seguridad

### Prioridad P0 (inmediato)

- [ ] Verificar que `.env` está en `.gitignore` y no se commitea al repositorio.
- [ ] Asegurar permisos de archivo `600` en `.env` en todos los entornos.
- [ ] Documentar el proceso de rotación manual de `JWT_SECRET`.

### Prioridad P1 (1-2 semanas)

- [ ] Implementar rotación automática de JWT_SECRET (dual-key rotation).
- [ ] Agregar rate limiting por usuario autenticado (además de por IP).
- [ ] Implementar account lockout después de N intentos fallidos (no solo rate limit).

### Prioridad P2 (1-3 meses)

- [ ] Evaluar e implementar HashiCorp Vault o equivalentes cloud.
- [ ] Contratar pentest por tercera parte independiente.
- [ ] Implementar WAF (Cloudflare, AWS WAF, o ModSecurity).
- [ ] Encriptar backups con `pg_dump --cipher-algo=aes256`.

### Prioridad P3 (3-6 meses)

- [ ] SOC 2 Type I o equivalente para manejo de datos sensibles.
- [ ] Cumplimiento Ley 29733 (Protección de Datos Personales).
- [ ] Bug bounty program o programa de divulgación responsable.
