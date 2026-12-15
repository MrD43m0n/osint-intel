# ADR-0006: Migrar de `python-jose` a `PyJWT` en vez de documentar el riesgo como aceptado

**Estado:** Aceptado
**Fecha:** 2026-12-14 (ronda 9)
**Relacionado:** `RSK-010` de `docs/audit/17_RISK_REGISTER.md`; sección 33 de `docs/audit/19_CHANGES_APPLIED.md`

## Contexto

La sección 33 de `19_CHANGES_APPLIED.md` (2026-12-14, ronda 9) documenta el cierre de un cabo suelto explícito de `RSK-010` ("Ataque a Cadena de Suministro"): `python-jose` no tenía fix upstream para `CVE-2024-33663`/`PYSEC-2024-232` y el proyecto estaba prácticamente sin mantenimiento, y su dependencia transitiva `ecdsa` 0.19.2 era vulnerable al timing attack Minerva, también sin fix.

Antes de delegar la tarea de migración se hizo una verificación explícita (búsqueda web + lectura de código) del riesgo práctico real para este proyecto: `backend/app/core/auth.py` ya mitigaba el vector específico del CVE, porque usa un allowlist explícito de algoritmo (`algorithms=[settings.JWT_ALGORITHM]`) con `JWT_ALGORITHM="HS256"` simétrico — no el escenario ECDSA/asimétrico sobre el que actúa el CVE. Es decir: el riesgo práctico de este CVE puntual, para el uso real que osint-intel hace de `python-jose`, ya era bajo.

Pese a eso, `python-jose` seguía siendo una dependencia sin mantenimiento que arrastraba innecesariamente a `ecdsa` (vulnerable por su propia vulnerabilidad Minerva, independiente del CVE del JWT).

## Decisión

Se migró `python-jose[cryptography]` a `PyJWT>=2.8.0` en los 4 puntos del backend que usaban `jose`:

- `backend/requirements.txt`: reemplazo de la dependencia.
- `backend/app/core/auth.py` y `backend/app/routes/auth.py`: `from jose import JWTError, jwt` → `import jwt`; `except JWTError` → `except jwt.PyJWTError`. La API de `encode`/`decode` es idéntica para HS256, sin cambio de comportamiento.
- `backend/app/core/ws_auth.py`: se quita el import de `JWTError` (el `except (JWTError, Exception)` ya era equivalente a `except Exception`, sin cambio de comportamiento).
- `backend/app/main.py`: se quita un import de `JWTError` que ya estaba muerto (sin uso) antes de este cambio, detectado de paso.

Se verificó con `pip show`/`pip list` que ni `python-jose` ni `ecdsa` siguen instalados tras la migración, y con `pip check` que nada más en el entorno depende de `ecdsa`/`rsa`. Los tests de autenticación (`pytest -k "auth or jwt or token"`: 20 passed, 3 failed) y de servicios/core (`pytest -m "service or core"`: 14 passed, 2 failed) no muestran regresiones — los fallos son preexistentes e infraestructurales (sin relación con JWT), confirmado explícitamente en la sección 33.

## Alternativas consideradas

- **No cambiar nada y documentar el riesgo como aceptado** (dado que el vector práctico del CVE específico ya estaba mitigado por el uso de HS256 con allowlist): esta fue la alternativa real evaluada y descartada explícitamente — se decidió migrar igualmente porque `python-jose` seguía siendo una dependencia sin mantenimiento (más allá de este CVE puntual) y arrastraba a `ecdsa`, que tiene su propia vulnerabilidad sin fix (Minerva). El riesgo de supply chain de mantener una dependencia huérfana no se resuelve solo con mitigar el vector de un CVE conocido.
- **Migrar solo `auth.py`/`routes/auth.py` y dejar `ws_auth.py`/`main.py` sin tocar**: no se documenta como alternativa evaluada explícitamente; se infiere razonablemente (marcado como inferencia, no decisión documentada) que se descartó por consistencia — dejar `jose` instalado solo para un import muerto o un `except` ya equivalente a `Exception` no habría eliminado la dependencia del entorno, que era el objetivo real.

## Consecuencias

**Positivas:**
- `python-jose` y su transitiva `ecdsa` ya no están en `requirements.txt` ni en el entorno real (confirmado con `pip show`/`pip list`/`pip check`), cerrando el cabo suelto específico de `RSK-010` sobre estas dos dependencias.
- `PyJWT` es la librería JWT para Python activamente mantenida y usa `cryptography` directamente, sin arrastrar a `ecdsa`.
- La migración no cambió el comportamiento de autenticación: misma API de `encode`/`decode` para HS256, mismos tests de auth pasando.
- De paso se eliminó un import muerto (`JWTError` en `main.py`), reduciendo el conteo de hallazgos `F401` de `ruff` (3→2 en los archivos tocados).

**Negativas / trade-offs, incluyendo qué queda pendiente:**
- `RSK-010` sigue con estado "Mitigado parcialmente", no cerrado del todo: el cabo suelto explícito que queda abierto son las dependencias **npm del frontend**, que siguen sin triar (fuera de alcance de esta tarea, acotada a backend/Python).
- Apareció un warning nuevo y benigno (`InsecureKeyLengthWarning` de PyJWT) en `tests/test_auth.py`, porque el secreto de prueba de `conftest.py` (30 bytes) es más corto que el mínimo recomendado de 32 bytes para HS256; `python-jose` no emitía esta advertencia. Es un secreto de test explícitamente marcado como no-productivo — no requirió acción, pero es una diferencia de comportamiento a tener en cuenta si el warning se repite en logs reales.
- `pip-audit`/`npm audit` en CI siguen configurados como no bloqueantes (`continue-on-error: true`); la decisión de cuándo deben bloquear el build sigue pendiente (mitigación propuesta de `RSK-010`, aún abierta).
