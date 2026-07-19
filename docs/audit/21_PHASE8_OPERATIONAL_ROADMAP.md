# FASE 8 — Piloto Institucional: Roadmap Operacional

## Estado actual

**Maturidad**: Piloto avanzado / Preproducción (evaluación: 59% promedio en 7 dominios)

## Objetivo

Despliegue controlado con usuarios reales, capacitación, monitoreo, retroalimentación y corrección continua.

---

## 1. Pre-requisitos para piloto

| Requisito | Estado | Acción requerida |
|-----------|--------|------------------|
| Autenticación JWT funcional | ✅ Listo | — |
| Rate limiting habilitado | ✅ Listo | — |
| Health checks operativos | ✅ Listo | — |
| Backup automatizado | ✅ Listo | Configurar cron en servidor |
| Logging estructurado | ✅ Listo | — |
| Métricas básicas | ✅ Listo | — |
| Frontend test framework | ❌ Pendiente | Instalar Vitest + tests básicos |
| E2E tests | ❌ Pendiente | Instalar Playwright |
| HTTPS/TLS | ❌ Pendiente | Configurar reverse proxy (nginx/caddy) |
| Usuarios de prueba | ❌ Pendiente | Crear 3-5 cuentas (admin, analyst, viewer) |
| Capacitación básica | ❌ Pendiente | Preparar guía de usuario |
| Monitoreo básico | ⚠️ Parcial | Configurar alertas básicas |

---

## 2. Plan de despliegue (Piloto)

### Semana 1-2: Preparación

- [ ] Configurar servidor de piloto (mínimo: 4 CPU, 8GB RAM, 50GB SSD)
- [ ] Instalar Docker + Docker Compose
- [ ] Configurar reverse proxy con TLS (nginx o caddy)
- [ ] Configurar backups automatizados (cron diario)
- [ ] Crear cuentas de usuario para piloto
- [ ] Preparar guía de usuario rápida
- [ ] Configurar monitoreo básico (health checks + alertas)

### Semana 3-4: Despliegue

- [ ] Desplegar stack completo en servidor de piloto
- [ ] Verificar todos los servicios (DB, Redis, Kafka, backend, frontend)
- [ ] Cargar datos iniciales (fuentes de noticias, CNAT)
- [ ] Verificar pipeline de ingesta funcional
- [ ] Verificar risk engine operativo
- [ ] Realizar pruebas de usuario con equipo interno

### Semana 5-8: Operación

- [ ] Operar piloto con 3-5 usuarios reales
- [ ] Recopilar retroalimentación semanal
- [ ] Corregir bugs críticos identificados
- [ ] Ajustar configuración de risk engine según feedback
- [ ] Documentar problemas y soluciones
- [ ] Evaluar métricas de uso (login frequency, features used, errors)

---

## 3. Capacitación

### Para administradores

- Gestión de usuarios (crear, desactivar, cambiar roles)
- Configuración del sistema (variables de entorno)
- Monitoreo de salud (health checks, métricas)
- Backup y restore
- Resolución de problemas comunes

### Para analistas

- Navegación del dashboard
- Interpretación de eventos y alertas
- Uso del mapa interactivo
- Generación de reportes (situational reports)
- Consulta de incidentes (COP)

### Para visualizadores

- Acceso de solo lectura
- Navegación básica del dashboard
- Interpretación de indicadores de riesgo

---

## 4. Monitoreo durante piloto

| Métrica | Frecuencia | Umbral de alerta |
|---------|------------|------------------|
| Uptime del servicio | Continuo | < 99% |
| Tiempo de respuesta API | Continuo | > 2s (p95) |
| Errores 5xx | Continuo | > 5/hora |
| Tasa de ingesta | Diario | < 10 items/hora |
| Uso de memoria | Continuo | > 80% |
| Uso de disco | Diario | > 80% |
| Connexiones DB pool | Continuo | > 80% del máximo |
| Redis hit rate | Diario | < 80% |

---

## 5. Retroalimentación y mejora

### Ciclo de retroalimentación

1. **Recolección**: Formulario simple + reunión semanal
2. **Clasificación**: Bug / Mejora / Nueva funcionalidad
3. **Priorización**: Crítico (1 día) / Importante (1 semana) / Futuro (backlog)
4. **Implementación**: fixes inmediatos + mejoras planificadas
5. **Validación**: Confirmar con usuario que reportó

### Métricas de éxito del piloto

| Métrica | Objetivo |
|---------|----------|
| Satisfacción del usuario | ≥ 7/10 |
| Tasa de errores reportados | < 5/semana después de semana 2 |
| Uptime | ≥ 99% |
| Tiempo de respuesta | < 2s (p95) |
| Features utilizadas | ≥ 60% de las disponibles |

---

## 6. Criterios de éxito para pasar a producción

- [ ] Uptime ≥ 99% durante 4 semanas consecutivas
- [ ] Satisfacción del usuario ≥ 7/10
- [ ] < 5 bugs críticos abiertos
- [ ] Todos los endpoints con rate limiting
- [ ] Backup automatizado verificado (restore test)
- [ ] TLS habilitado y funcionando
- [ ] Logging estructurado funcionando
- [ ] Métricas básicas monitoreadas
- [ ] Documentación de usuario completa
- [ ] Plan de DR documentado (aunque no implementado)

---

## 7. Riesgos del piloto

| Riesgo | Probabilidad | Impacto | Mitigación |
|--------|-------------|---------|------------|
| Caída del servidor | Media | Alto | Backup diario, restore test |
| Pérdida de datos | Baja | Crítico | Backup + verificación |
| Usuario frustrado | Media | Medio | Capacitación + soporte rápido |
| Performance degradada | Baja | Medio | Monitoreo + métricas |
| Seguridad comprometida | Baja | Crítico | Rate limiting + auth + HTTPS |

---

## 8. Costos estimados del piloto

| Concepto | Costo mensual (estimado) |
|----------|-------------------------|
| Servidor cloud (4 CPU, 8GB) | $50-100 USD |
| Dominio + TLS | $10-20 USD |
| Soporte técnico (horas) | $200-400 USD |
| **Total piloto (2 meses)** | **$520-1,040 USD** |

---

## 9. Decisión sugerida

**Proceder con piloto limitado** (3-5 usuarios, 2 meses). El sistema está técnicamente listo para un piloto controlado. Los gaps identificados (frontend tests, HA, DR) no bloquean un piloto pero sí una producción formal.

**Criterio de salida del piloto**: Si cumple los criterios de éxito, avanzar a Fase 9 (Preproducción con HA, DR formal, stack de observabilidad completo).
