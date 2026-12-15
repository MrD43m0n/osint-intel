# ADR-0005: Redis AOF (`--appendfsync everysec`) en vez de RDB o ambos, para persistencia

**Estado:** Aceptado
**Fecha:** 2026-12-07
**Relacionado:** `RSK-005` de `docs/audit/17_RISK_REGISTER.md`; sección 15 de `docs/audit/19_CHANGES_APPLIED.md`

## Contexto

`RSK-005` documentaba que Redis se ejecutaba sin ninguna configuración de persistencia (ni RDB ni AOF): un reinicio o fallo del contenedor perdía por completo los rate limits, la caché de eventos (`RedisCache`), el estado de entidades y las métricas en memoria. Severidad 3 (Media), Probabilidad 3 (Media) en el registro de riesgos antes de esta mitigación.

Este cambio tocó `docker-compose.yml`, lo cual normalmente está prohibido sin confirmación explícita del usuario según las reglas del proyecto ("No modificar `docker-compose.yml`... sin confirmación explícita") — la sección 15 deja constancia de que esta ronda fue "autorizada explícitamente por el usuario como excepción puntual a la regla", y que el alcance se limitó deliberadamente a persistencia: Redis Sentinel (failover multi-nodo) quedó fuera, cubierto por `PW-I01` (HA deployment).

Antes de aplicar el cambio se revisaron los dos consumidores reales de Redis en el backend (`RedisRateLimiter` en `rate_limiter.py`, `RedisCache` en `redis_cache.py`) para confirmar que ninguno asume que Redis arranca vacío: `RedisRateLimiter` usa claves de ventana de tiempo con `EXPIRE` explícito (los TTL se persisten igual en AOF/RDB), y `RedisCache` simplemente lee/escribe por clave sin asumir un estado inicial — por lo que persistir datos entre reinicios no introduce ningún comportamiento sorpresivo en el código existente.

## Decisión

Agregar al servicio `redis` de `docker-compose.yml` `command: redis-server --appendonly yes --appendfsync everysec` y un volumen nombrado `redis_data:/data` (mismo patrón ya usado para `postgres_data`/`uploads_data` en el mismo archivo), sin tocar ningún otro servicio ni variable de entorno/secreto.

## Alternativas consideradas

- **RDB (snapshots periódicos) en vez de AOF**: habría significado ventanas de pérdida de datos más amplias entre snapshots (por defecto, minutos) — menos alineado con el objetivo de la mitigación (rate limits y caché que cambian constantemente, donde una ventana de pérdida grande reduce el valor de la mitigación).
- **AOF con `--appendfsync always` (fsync en cada escritura) en vez de `everysec`**: habría dado la garantía de durabilidad más fuerte posible, pero a un costo de latencia por escritura explícitamente documentado como indeseable en la propia opción de Redis para cargas de alto volumen como rate limiting; `everysec` es el punto medio estándar recomendado por Redis para la mayoría de cargas (pérdida máxima de ~1 segundo de escrituras ante un crash, con impacto de performance mucho menor que `always`) — esta comparación específica de las tres opciones de `appendfsync` (`always`/`everysec`/`no`) es una inferencia razonable sobre el comportamiento documentado de Redis, no una evaluación explícitamente registrada en los documentos de auditoría del proyecto.
- **RDB + AOF combinados**: habría dado restart más rápido (RDB) junto con mejor durabilidad (AOF), pero añade más complejidad operativa (dos mecanismos de persistencia coexistiendo, snapshots periódicos adicionales) para una mitigación cuyo alcance se definió deliberadamente como mínimo — no se adoptó, consistente con el alcance acotado explícito de la ronda.
- **Redis Sentinel (failover automático) en esta misma ronda**: considerada pero descartada explícitamente — es un esfuerzo de infraestructura mayor (multi-nodo) que corresponde a `PW-I01` (alta disponibilidad), no al alcance mínimo de "solo AOF + volumen" autorizado puntualmente para esta ronda.
- **No tocar `docker-compose.yml` y esperar una ronda de infraestructura dedicada**: descartada porque el usuario autorizó explícitamente la excepción puntual a la regla general de no tocar ese archivo, dado que el cambio era acotado y de bajo riesgo.

## Consecuencias

**Positivas:**
- Un reinicio normal de contenedor o host ya no implica pérdida total de datos en Redis — confirmado como razón para bajar la Probabilidad del riesgo de 3 (Media) a 2 (Baja) y la Prioridad de 9 a 6 ("Baja — Monitorear") en `docs/audit/17_RISK_REGISTER.md`.
- Ningún consumidor real de Redis en el backend (`RedisRateLimiter`, `RedisCache`) requirió cambios de código: la revisión confirmó que ambos ya manejan correctamente el TTL/estado persistido sin asumir un arranque en vacío.
- El cambio quedó acotado a una sola línea `command:` y un volumen, siguiendo el mismo patrón ya establecido para otros volúmenes del proyecto (`postgres_data`, `uploads_data`), minimizando el riesgo de la excepción puntual a la regla de no tocar `docker-compose.yml`.

**Negativas / trade-offs, incluyendo qué queda pendiente:**
- **No se pudo verificar end-to-end**: sin Docker disponible en el entorno donde se aplicó el cambio, no se confirmó que `redis-server` arranque con esas flags, que `appendonly.aof` se escriba realmente en el volumen, ni que los datos sobrevivan a un `docker compose restart redis`/`down && up` real — queda como verificación pendiente para el próximo despliegue real con Docker disponible.
- El riesgo residual de `RSK-005` no desaparece, solo se reduce: un fallo de disco o corrupción del volumen sigue perdiendo los datos (no hay replicación), y no hay failover automático sin Redis Sentinel — eso sigue dependiendo de `PW-I01`, sin ítem `PW-*` propio asociado a `RSK-005` en el backlog (confirmado por grep en la sección 15).
- Efecto secundario observable, no un bug: contadores `INCRBY` sin expiración (`osint:metrics:*`) y las listas `alert_queue`/`recent_events` ahora persisten entre reinicios en vez de reiniciar en cero — comportamiento deseado por esta mitigación, pero que podría sorprender a un analista que esperara ver contadores en cero tras un reinicio planificado si no está al tanto de este cambio.
