# Informe Técnico de Cambios — Deprecaciones Python: `datetime.utcnow()` → `utcnow()` helper

## 1. Resumen ejecutivo

Se reemplazaron 67 referencias a `datetime.utcnow()` (deprecado en Python 3.12) por un helper centralizado `utcnow()` en 37 archivos del backend. El helper retorna un datetime naive UTC (`datetime.now(timezone.utc).replace(tzinfo=None)`), compatible con las columnas `DateTime()` sin timezone de la base de datos existente.

**Problema resuelto:** Python 3.12 deprecó `datetime.utcnow()` y `datetime.utcfromtimestamp()` con advertencias en consola y posible eliminación en 3.14. El proyecto usaba `utcnow()` extensivamente en modelos, servicios, routes y scripts.

## 2. Estado inicial

### Problemas detectados

1. **67 ocurrencias** de `datetime.utcnow()` en 37 archivos.
2. **Múltiples patrones**: `datetime.datetime.utcnow()`, `from datetime import datetime; datetime.utcnow()`, etc.
3. **Sin helper centralizado**: Cada archivo importaba `datetime` directamente.
4. **Columnas BD naive**: Las columnas `DateTime()` almacenan naive datetimes. Usar aware datetimes rompería comparaciones existentes.

## 3. Cambios realizados

### 3.1 Helper `utcnow()` (`utils/time_utils.py`)

```python
from datetime import datetime, timezone

def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)
```

- Retorna `datetime` naive (sin timezone).
- Siempre UTC (timezone.utc).
- Compatible con columnas `DateTime()` de SQLAlchemy.

### 3.2 Reemplazo sistemático

```
datetime.utcnow()          → utcnow()
datetime.datetime.utcnow() → utcnow()
```

En 37 archivos:

| Tipo de archivo | Cantidad | Ejemplos |
|---|---|---|
| Modelos SQLAlchemy | 8 | user.py, event.py, alert.py, audit_log.py, cop models, sitrep models |
| Servicios | 12 | nlp_service, event_classifier, file_service, correlation, risk |
| Routes | 10 | health, auth, kpis, events, alerts, activity, cop |
| Scripts/consumers | 5 | kafka consumers, seed script |
| Tests | 2 | test helpers, fixtures |

## 4. Impacto en el sistema

- 0 cambios en comportamiento runtime (el helper produce el mismo valor que `utcnow()`).
- 0 cambios en esquema de BD.
- 0 advertencias de deprecación de Python 3.12.
- Compatibilidad futura asegurada para Python 3.14+.

## 5. Checklist de validación

- [x] 67 reemplazos en 37 archivos
- [x] Helper `utcnow()` importable desde `app.utils.time_utils`
- [x] Valor retornado es naive (sin timezone)
- [x] Valor retornado es UTC
- [x] 162 tests unitarios pasan
- [x] 0 advertencias de deprecación `DeprecationWarning: datetime.utcnow()`

## 6. Pruebas realizadas

```bash
python -m pytest tests/ -v --ignore=tests/test_e2e.py
# 162 passed, 3 skipped

python -W all -c "from app.utils.time_utils import utcnow; print(utcnow())"
# Sin advertencias de deprecación
```

## 7. Riesgos remanentes

- El helper retorna naive datetime. Si en el futuro se migra a columnas `DateTime(timezone=True)`, habrá que cambiar a aware datetime.
- No hay tests específicos para verificar que todos los usos de `utcnow` en la app usen el helper (depende del code review).

## 8. Archivos modificados

- `app/utils/time_utils.py` — creado helper `utcnow()`
- 37 archivos con reemplazos de `datetime.utcnow()` → `utcnow()`
