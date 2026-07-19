# 18. Hoja de Ruta de Implementación

| Campo | Valor |
|-------|-------|
| **Proyecto** | OSINT Intel |
| **Fecha** | Julio 2026 |
| **Estado actual** | Piloto avanzado / Preproducción |
| **Objetivo final** | Sistema crítico nivel estatal |
| **Horizonte** | 6–12 meses |

---

## 1. Visión General

```
Mes 1       Mes 2       Mes 3       Mes 4       Mes 5       Mes 6       Mes 9       Mes 12
├───────────┼───────────┼───────────┼───────────┼───────────┼───────────┼───────────┤
│  Fase 1   │  Fase 2                │    Fase 3              │    Fase 4              │
│ Testing   │ Infra HA               │ Observabilidad         │ Seguridad formal       │
│ + Fixes   │ + DR                    │ + Kafka cluster       │ + Compliance           │
│           │                        │                       │                       │
│           │                        │         Fase 5                       Fase 6    │
│           │                        │    Command Center          State-level deploy  │
│           │                        │    (WS, multi-screen)     (HA, geo-redundancy) │
├───────────┼───────────┼───────────┼───────────┼───────────┼───────────┼───────────┤
│Piloto     │Piloto     │Producción │Producción │Producción │Uso       │Sistema    │
│controlado │avanzado   │temprana   │estable    │estable    │estatal   │crítico    │
└───────────┴───────────┴───────────┴───────────┴───────────┴───────────┴───────────┘
```

---

## 2. Fase 1 — Testing y Deprecaciones (Semanas 1–2)

**Objetivo:** Cerrar la deuda técnica P1 más accesible y establecer base de calidad para frontend.

| # | Tarea | Dependencias | Esfuerzo | Entregable |
|---|-------|-------------|----------|------------|
| 1.1 | Setup Vitest + React Testing Library | Ninguna | 2 días | Configuración funcional |
| 1.2 | Tests de stores (Zustand) | 1.1 | 2 días | Tests unitarios de stores |
| 1.3 | Tests de servicios API | 1.1 | 2 días | Tests de comunicación con backend |
| 1.4 | Tests de componentes críticos | 1.1 | 5 días | Tests de Dashboard, Login, COP |
| 1.5 | Tests de utilidades y hooks | 1.1 | 2 días | Tests de helpers y custom hooks |
| 1.6 | Integrar tests en CI pipeline | 1.1–1.5 | 1 día | CI ejecuta tests de frontend |
| 1.7 | Corregir PydanticDeprecatedSince20 | Ninguna | 1 día | Warnings eliminados |
| 1.8 | Corregir StarletteDeprecationWarning | Ninguna | 0.5 día | Warnings eliminados |
| 1.9 | Ejecutar y documentar exercise de DR | Ninguna | 2 días | Documento con resultados |

**Criterio de éxito:**
- [ ] Vitest ejecutando en CI sin errores
- [ ] Cobertura mínima 40% en componentes críticos
- [ ] 0 deprecation warnings en pytest
- [ ] Exercise de DR documentado con RTO medido

**Resultado esperado:** Piloto controlado validado con testing completo.

---

## 3. Fase 2 — Infraestructura HA y DR (Semanas 3–6)

**Objetivo:** Eliminar puntos únicos de fallo y establecer recuperación verificada.

| # | Tarea | Dependencias | Esfuerzo | Entregable |
|---|-------|-------------|----------|------------|
| 2.1 | Configurar load balancer (nginx) | Ninguna | 3 días | LB distribuyendo tráfico |
| 2.2 | PostgreSQL streaming replication | 2.1 | 5 días | Primary + replica sincronizada |
| 2.3 | WAL archiving + PITR | 2.2 | 3 días | Point-in-time recovery funcional |
| 2.4 | Redis AOF persistence | Ninguna | 1 día | Datos persistidos tras restart |
| 2.5 | Redis Sentinel (failover automático) | 2.4 | 3 días | Failover automático probado |
| 2.6 | FastAPI multi-worker (Gunicorn) | 2.1 | 1 día | 4 workers UVicorn |
| 2.7 | Kafka cluster 3 brokers | Ninguna | 5 días | Cluster funcional, RF=3 |
| 2.8 | Backup off-site automatizado | 2.2 | 2 días | Copias en almacenamiento remoto |
| 2.9 | Documentación de despliegue multi-node | 2.1–2.8 | 2 días | Runbook de despliegue |

**Criterio de éxito:**
- [ ] Fallo de un nodo no interrumpe el servicio
- [ ] PostgreSQL replica recibe cambios en < 1s
- [ ] Failover de Redis ocurre en < 10s
- [ ] Kafka pierde 0 mensajes ante fallo de broker
- [ ] Backup off-site verificado semanalmente

**Resultado esperado:** Producción temprana con redundancia básica.

---

## 4. Fase 3 — Observabilidad y Escalabilidad (Meses 2–3)

**Objetivo:** Monitoreo externo, visualización de métricas, y capacidad de escalar.

| # | Tarea | Dependencias | Esfuerzo | Entregable |
|---|-------|-------------|----------|------------|
| 3.1 | Integrar OpenTelemetry (tracing) | Ninguna | 5 días | Distributed tracing funcional |
| 3.2 | Configurar Prometheus (scraping) | Ninguna | 2 días | Métricas exportadas en /metrics |
| 3.3 | Desplegar Grafana + dashboards | 3.2 | 5 días | Dashboards de pipeline, API, infra |
| 3.4 | Configurar alertas (Slack/email) | 3.2 | 2 días | Alertas para errores críticos |
| 3.5 | Kafka consumer groups escalables | 2.7 | 3 días | Múltiples consumidores por topic |
| 3.6 | CDN para frontend (nginx caching) | Ninguna | 2 días | Assets cacheados en browser |
| 3.7 | CD pipeline automatizado | Ninguna | 3 días | Deploy automático a staging |
| 3.8 | Container scanning (Trivy) en CI | Ninguna | 1 día | Imágenes escaneadas antes de deploy |
| 3.9 | NLP quality metrics dashboard | 3.3 | 3 días | Monitoreo de calidad NLP |
| 3.10 | Dashboard de latencia y throughput | 3.3 | 2 días | Visibilidad de performance |

**Criterio de éxito:**
- [ ] Grafana accesible con dashboards actualizados en tiempo real
- [ ] Alertas configuradas para: error rate > 5%, latency p95 > 2s, Kafka lag > 1000
- [ ] OpenTelemetry tracing visible para requests completos
- [ ] CD pipeline ejecuta tests + scan + deploy a staging automáticamente

**Resultado esperado:** Producción estable con monitoreo completo.

---

## 5. Fase 4 — Seguridad Formal y Compliance (Meses 2–3, paralela a Fase 3)

**Objetivo:** Validación externa de seguridad y cumplimiento normativo.

| # | Tarea | Dependencias | Esfuerzo | Entregable |
|---|-------|-------------|----------|------------|
| 4.1 | Gestión de secretos (Vault) | Ninguna | 5 días | Secretos en Vault, rotación auto |
| 4.2 | WAF / protección DDoS | Ninguna | 3 días | Cloudflare o ModSecurity |
| 4.3 | HTTPS / TLS en toda la pila | Ninguna | 2 días | Certificados Let's Encrypt |
| 4.4 | Penetration testing (externo) | 4.1–4.3 | 2 semanas | Reporte de hallazgos |
| 4.5 | Corrección de hallazgos del pentest | 4.4 | 1–2 semanas | Todos los HIGH/MEDIUM corregidos |
| 4.6 | Revisión compliance Ley 29733 | Ninguna | 2 semanas | Privacy Impact Assessment |
| 4.7 | Implementación de controles compliance | 4.6 | 2 semanas | Consentimiento, retención, right to erasure |
| 4.8 | SBOM + hash pinning | Ninguna | 2 días | Software Bill of Materials |
| 4.9 | Plan de respuesta a incidentes | Ninguna | 1 semana | Documento + playbook |
| 4.10 | SLA formal con métricas | Ninguna | 3 días | SLA documentado y monitoreado |

**Criterio de éxito:**
- [ ] Pentest completado sin hallazgos CRITICAL/HIGH abiertos
- [ ] Compliance con Ley 29733 verificada por asesor legal
- [ ] Vault operativo con rotación automática de secretos
- [ ] TLS en todos los endpoints
- [ ] Plan de incidentes documentado y probado

**Resultado esperado:** Uso institucional con validación de seguridad y legal.

---

## 6. Fase 5 — Centro de Comando (Meses 3–6)

**Objetivo:** Funcionalidades de puesto de comando para operaciones en tiempo real.

| # | Tarea | Dependencias | Esfuerzo | Entregable |
|---|-------|-------------|----------|------------|
| 5.1 | WebSocket para actualizaciones en tiempo real | Fase 3 | 1 semana | WebSocket con auth JWT |
| 5.2 | Multi-screen / video wall layout | 5.1 | 2 semanas | Layout para múltiples pantallas |
| 5.3 | Dashboard de situación en tiempo real | 5.1 | 2 semanas | Mapa + eventos + alertas live |
| 5.4 | Gestión de incidentes operativa | 5.3 | 2 semanas | Workflow de incidentes |
| 5.5 | Reportes SITREP automatizados | Fase 3 | 1 semana | Generación automática de reportes |
| 5.6 | Integración con fuentes externas en vivo | 5.1 | 1 semana | Data feeds en tiempo real |
| 5.7 | Alertas sonoras/visuales para operador | 5.1 | 1 semana | Sistema de alertas multi-canal |

**Criterio de éxito:**
- [ ] WebSocket entregando actualizaciones en < 500ms
- [ ] Video wall funcional con 4+ pantallas
- [ ] Operador puede monitorear situación en tiempo real
- [ ] SITREP generado en < 30 segundos

**Resultado esperado:** Centro de comando operacional para inteligencia.

---

## 7. Fase 6 — Despliegue Nivel Estatal (Meses 6–12)

**Objetivo:** Sistema crítico con HA completa, geo-redundancia, y DR probado.

| # | Tarea | Dependencias | Esfuerzo | Entregable |
|---|-------|-------------|----------|------------|
| 6.1 | Multi-AZ / multi-region deployment | Fase 2 | 4 semanas | Infraestructura geográfica |
| 6.2 | Residencia de datos en territorio nacional | 6.1 | 1 semana | Verificación legal de data residency |
| 6.3 | DR site completo (active-passive) | Fase 2 | 3 semanas | Sitio de recuperación operativo |
| 6.4 | Simulacro de DR trimestral | 6.3 | 1 semana cada uno | Ejercicios documentados |
| 6.5 | Certificación de seguridad | Fase 4 | 2–3 meses | Certificado de entidad competente |
| 6.6 | Auditoría de código por tercero | Fase 4 | 1 mes | Reporte de auditoría independiente |
| 6.7 | BCP formal y probado | 6.3 | 2 semanas | Plan de continuidad documentado |
| 6.8 | SLA 99.95%+ con monitoreo | Fase 3 | 1 semana | SLA medido y reportado |
| 6.9 | Auto-scaling horizontal | Fase 3 | 2 semanas | Escalamiento automático por carga |
| 6.10 | Integración con sistemas oficiales | Fase 5 | 1–2 meses | APIs de interoperabilidad |

**Criterio de éxito:**
- [ ] Disponibilidad 99.95%+ medida por 3 meses
- [ ] DR probado con RTO < 4 horas y RPO < 1 hora
- [ ] Datos residenciados en territorio nacional
- [ ] Certificación de seguridad vigente
- [ ] BCP ejecutado y documentado

**Resultado esperado:** Sistema crítico nivel estatal, certificado y auditado.

---

## 8. Timeline Gantt (Texto)

```
SEMANA  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15 16 17 18 19 20 21 22 23 24
        │  │  │  │  │  │  │  │  │  │  │  │  │  │  │  │  │  │  │  │  │  │  │  │
F1      ▓▓▓▓▓▓▓▓░░░░                                                           Testing
F2           ░░░░░░▓▓▓▓▓▓▓▓▓▓░░░░                                              HA + DR
F3                                    ░░░░░░▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓                 Observ.
F4                    ░░░░▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓                Security
F5                                                  ░░░░░░░░░░▓▓▓▓▓▓▓▓▓▓▓▓▓▓   Command
F6                                                                    ░░░░░░░░░▓▓▓▓▓▓▓▓ State

LEYENDA: ▓▓ = Trabajo activo    ░░ = Planificación / preparación

FASES PARALELAS:
F2 paralela a F3 (infraestructura base)
F3 paralela a F4 (observabilidad + seguridad)
F5 depende de F3 (necesita observabilidad base)
F6 depende de F2+F4 (necesita HA + seguridad formal)
```

---

## 9. Presupuesto Estimado por Fase

| Fase | Desarrollo (USD) | Infraestructura (USD) | Externo (USD) | Total (USD) |
|------|-------------------|-----------------------|---------------|-------------|
| F1: Testing | $2,000 – $4,000 | — | — | $2,000 – $4,000 |
| F2: HA + DR | $3,000 – $6,000 | $5,000 – $12,000 | — | $8,000 – $18,000 |
| F3: Observabilidad | $3,000 – $6,000 | $2,000 – $5,000 | — | $5,000 – $11,000 |
| F4: Seguridad | $2,000 – $4,000 | $1,000 – $3,000 | $5,000 – $12,000 | $8,000 – $19,000 |
| F5: Command Center | $8,000 – $15,000 | — | — | $8,000 – $15,000 |
| F6: State-level | $10,000 – $20,000 | $15,000 – $40,000 | $10,000 – $30,000 | $35,000 – $90,000 |
| **Total** | **$28,000 – $55,000** | **$23,000 – $60,000** | **$15,000 – $42,000** | **$66,000 – $157,000** |

---

## 10. Hitos Clave

| Hito | Fecha objetivo | Dependencias |
|------|---------------|-------------|
| **M1:** Piloto controlado validado | Semana 2 | F1 completa |
| **M2:** Producción temprana (HA básico) | Semana 6 | F2 completa |
| **M3:** Monitoreo externo operativo | Semana 12 | F3 completa |
| **M4:** Seguridad formal validada | Semana 16 | F4 completa |
| **M5:** Centro de comando operacional | Semana 24 | F5 completa |
| **M6:** Sistema crítico nivel estatal | Semana 48 | F6 completa |

---

## 11. Riesgos del Roadmap

| Riesgo | Impacto en roadmap | Mitigación |
|--------|-------------------|------------|
| Retraso en F2 (HA) | Retrasa F3, F5, F6 | Ejecutar F3 y F4 en paralelo |
| Pentest con hallazgos críticos | Retrasa F4 y F5 | Iniciar pentest temprano, buffer de 2 semanas |
| Cambio de requisitos normativos | Extiende F4 | Monitorizar cambios legales mensualmente |
| Presupuesto insuficiente | Limita F5/F6 | Priorizar F1-F3 con presupuesto mínimo |
| Rotación de equipo | Retrasa todas las fases | Documentación completa + knowledge transfer |

---

## 12. Próximos Pasos Inmediatos (Semana 1)

1. Configurar Vitest + React Testing Library en frontend
2. Iniciar setup de tests para stores y servicios API
3. Iniciar exercise formal de backup/restore
4. Evaluar opciones de despliegue (on-premise vs. cloud)
5. Definir alcance del piloto controlado (usuarios, fuentes, duración)
