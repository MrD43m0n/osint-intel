# Módulo «Indicadores del estudio»

Módulo de la tesis que mide el proceso de comando y control con cuatro indicadores (D1 a D4), en un diseño preexperimental de un grupo con pretest (sin el sistema) y postest (con el sistema). Vive en la rama `feat/ejercicios-estudio`, en el worktree `osint-intel-estudio`, aislado del proyecto principal.

> **Datos de demostración.** Todo dato de demostración lleva `demo = true`, el participante `P99` con grado `DEMO`, y se borra con `purge_study_demo`. Ningún dato demo es un resultado de la investigación.

## 1. Alcance

- **Unidad de análisis:** el ejercicio simulado (E01 a E20), medido en pretest y postest.
- **Participantes:** P01 a P10, con perfil `operador` (registra, actualiza, integra y consulta) u `oficial` (decide con la información disponible).
- **Observador:** rol `admin`. Es el único que corrige evaluaciones, anula sesiones, carga fichas manuales y ve las claves de respuesta y los criterios.
- **Instrumentos digitales:** F-01 (tiempos por tarea), F-02 (integración de registros) y F-03 (disponibilidad oportuna de información).

## 2. Estado de las etapas

| Etapa | Contenido | Commit |
|---|---|---|
| 1 | Entorno aislado, bandera `STUDY_MODULE_ENABLED`, `.env.estudio` (ignorado por git) | `04d2dee` |
| 2 | Catálogo de ejercicios (E01 y E02 completos, E03 a E20 vacíos), congelado y versiones | `7b1b212` |
| 3 | Sesiones, participantes y carga manual de fichas del pretest | `e095e17` |
| 4 | Modo ejercicio del postest con cronómetros y lista de verificación | `bd9fe62` |
| 5 | Evaluación automática y corrección del observador con motivo | `967e82d` |
| 6 | Indicadores, resumen, progreso, exportación CSV y pantalla | `fb97b47` |
| 7 | Demo, pruebas E2E, documentación | (esta etapa) |

## 3. Arquitectura

**Tablas** (prefijo `study_`, migraciones encadenadas hasta la cabeza `a7c5e1d9f302`):

- `study_exercise_templates`, `study_template_tasks`, `study_template_seed_records`, `study_template_required_records`, `study_template_required_infos`: catálogo versionado. Una plantilla congelada no se modifica.
- `study_participants`, `study_sessions`, `study_session_tasks`, `study_session_records`, `study_session_infos`: sesiones. Una sesión no anulada es única por (plantilla, versión, fase, participante), por índice parcial de PostgreSQL.
- `study_results`: un valor oficial por (plantilla, versión, fase). Se recalcula al cerrar, corregir y anular.

**Servicios** (`backend/app/services/`):

- `study_catalog.py`, `study_sessions.py`: catálogo y ciclo de vida de sesiones y tareas.
- `study_evaluation.py`: evaluación automática de tareas y de la integración de F-02.
- `study_indicators.py`: fórmulas puras D1 a D4, con `Decimal`.
- `study_results.py`: cálculo agregado, resumen, progreso y CSV.
- `study_demo.py`: siembra y purga de datos demo.

**Rutas** (bajo `/study`, autenticadas; las escrituras exigen `analyst` o superior, y las acciones del observador exigen `admin`):

- Catálogo: `GET /templates`, `GET /templates/{id}`, `POST /templates/{id}/freeze`, `POST /templates/{id}/new-version`.
- Participantes: `GET /participants`, `POST /participants`, `GET /participants/{codigo}/resumen`.
- Sesiones: `GET /sessions`, `POST /sessions`, `GET /sessions/{id}`, `POST /sessions/{id}/start`, `POST /sessions/{id}/manual`, `POST /sessions/{id}/close`, `POST /sessions/{id}/void`.
- Tareas e informaciones: `POST /sessions/{id}/tasks/{tid}/start|finish`, `POST /sessions/{id}/infos/{iid}/available|no-disponible`, `PATCH /sessions/{id}/tasks/{tid}/override`, `PATCH /sessions/{id}/records/{rid}/override`.
- Resultados: `GET /results/exercises`, `GET /results/summary`, `GET /results/progress`, `GET /results/sessions/{id}`.
- Exportación: `GET /export/ancho.csv`, `GET /export/largo.csv`, `GET /export/tareas.csv`.

**Frontend:** `StudyCapturePage` (`/estudio-captura`, pretest, observador), `StudyExecutionPage` (`/estudio-ejecutar`, postest), `StudyIndicatorsPage` (`/indicadores`). El menú solo muestra el módulo cuando `GET /study/status` responde `enabled: true`.

## 4. Reglas de cálculo

Fórmulas del plan (no se modifican):

- **D1** = Σ duración de las tareas de registro y actualización correctas / N.º de esas tareas. En minutos. Mejora si baja.
- **D2** = registros integrados / registros requeridos × 100. Mejora si sube.
- **D3** = Σ duración de las consultas correctas / N.º de esas consultas. En minutos. Mejora si baja.
- **D4** = informaciones a tiempo / informaciones requeridas × 100. Mejora si sube.

Reglas que las implementan:

- Solo cuentan las tareas **correctas** en D1 y D3. Las incorrectas y las incompletas se reportan aparte.
- La duración sale de los **segundos exactos** guardados (`duracion_seg`).
- Una información sin minuto disponible cuenta en el denominador de D4, nunca en el numerador.
- Denominador en cero: el valor es `NULL` y se muestra «—». Nunca es 0.
- **Redondeo:** precisión completa durante el cálculo. Se redondea a 2 decimales con `ROUND_HALF_UP` (como Excel) solo al guardar y al mostrar. No se usa `float` ni `round()`.
- **Valor oficial:** cálculo **agregado** sobre todas las sesiones cerradas de un ejercicio y fase, no promedio de promedios.
- **Resumen por fase:** promedio simple de los valores guardados (ignora `NULL`). Variación = (postest − pretest) / pretest × 100. Si el pretest es 0 o `NULL`, la variación es `NULL`.

Ejemplo verificado en `backend/tests/test_study_indicators.py` (plan, sección 1.6): D1 = 25,17 min, D3 = 15,00 min, D2 = 62,50 %, D4 = 50,00 %. Si el postest da D1 = 10,00 min, la variación es −60,27 %.

## 5. Evaluación automática

- **Registro:** correcta si un incidente de `cop_incidents`, creado dentro de la ventana de la tarea, cumple todos los campos de `clave_respuesta` (tipo, región, severidad). Los números usan tolerancia configurable (por defecto 0). El texto se compara sin tildes, sin mayúsculas y con espacios normalizados.
- **Actualización:** igual, pero la fecha de referencia es la de actualización.
- **Consulta:** correcta si las claves de semilla declaradas son exactamente las esperadas.
- **Integración de F-02 al cerrar:** un registro queda integrado si **exactamente un** objeto creado en la sesión cumple su criterio. Cero coincidencias o más de una (duplicado) lo dejan sin integrar.
- **Detalle:** cada resultado guarda el valor esperado, el obtenido y si coincide, visible solo para el observador.
- **Corrección del observador:** cambia `correcta_final` o `integrado_final` con motivo obligatorio (mínimo 5 caracteres). Queda en la bitácora como `study.evaluacion.override`. La evaluación automática no se borra.

## 6. Puesta en marcha

Entorno aislado con sus propios puertos (frontend 3100, backend 8100, Postgres 5533, Redis 6380, Kafka 9192):

```powershell
docker compose --env-file .env.estudio -f docker-compose.yml -f docker-compose.estudio.yml config -q
docker compose --env-file .env.estudio -f docker-compose.yml -f docker-compose.estudio.yml up -d db redis
```

Carga de catálogo, congelado y datos demo (desde `backend/`, con la base migrada):

```powershell
python -m alembic upgrade head
python -m app.scripts.load_study_exercises
python -m app.scripts.seed_study_demo
python -m app.scripts.purge_study_demo
python -m app.scripts.purge_study_demo --confirmar
python -m app.scripts.recalcular_study_results
```

- `purge_study_demo` sin `--confirmar` solo simula. Con `--confirmar` borra las sesiones demo, el participante `P99` (si no tiene otras sesiones) y recalcula los resultados afectados.
- `recalcular_study_results` sirve para sesiones cerradas antes de existir el cálculo. Se ejecuta una vez tras desplegar la etapa 6.
- En la consola de Windows los acentos pueden verse mal. Ejecuta `$env:PYTHONUTF8 = "1"` antes del comando si ocurre.

### Incidentes del ejercicio y datos del escenario

- **Escenarios con lugares reales y datos ficticios.** E01 y E02 en su **versión 2** (`E01_v2.json`, `E02_v2.json`) usan lugares reales de Lima (Chosica, Chaclacayo, Cieneguilla, río Lurín). Los incidentes, las fuentes y los reportes son ficticios y así se indica en el título y el escenario. Las versiones 1 (`E01.json`, `E02.json`) quedan como historial; E01 v1 se congeló antes de este cambio y no se usa para nuevas sesiones.
- **Creación de incidentes en el COP.** El botón «Nuevo incidente» del Puesto de Comando crea el incidente con el mismo endpoint del resto del COP (`POST /c2/incidents`). Visible para analistas y administradores.
- **Declaración como artefacto.** En «Ejecutar ejercicio», mientras una tarea está en curso, el panel «Incidentes creados en esta tarea» lista los incidentes que el usuario creó desde el inicio de esa tarea. «Usar ID en la tarea» añade el ID al campo «IDs de artefactos». Los incidentes creados antes de iniciar la tarea no aparecen.
- **Carga de versiones nuevas.** El cargador acepta `E<código>.json` o `E<código>_v<versión>.json`, según la versión que contiene el archivo.

**Advertencia para pruebas:** `backend/tests/conftest.py` ejecuta `drop_all` sobre `DATABASE_URL`. Las pruebas deben apuntar siempre a una base `*_test` (p. ej. `osint_estudio_test`). Ejecutarlas con la URL de la base de desarrollo borra sus tablas. Ocurrió una vez durante esta etapa y la base se reconstruyó con las migraciones.

## 7. Pruebas

Último resultado verificado en esta etapa:

| Suite | Resultado |
|---|---|
| Backend (`pytest tests`) | 695 pasan, 19 omitidas, 0 fallan |
| `ruff check app/` | sin errores |
| `alembic check` | sin operaciones pendientes |
| Migración | subir, bajar y volver a subir: correcto |
| Frontend (`vitest run`) | 539 pasan en 51 archivos |
| `tsc -b`, `eslint .`, `vite build` | correctos |
| E2E (`playwright test`) | 15 pasan, 2 omitidas (ya omitidas en `events.spec.ts` antes de este módulo) |

Las E2E del módulo (`frontend/e2e/estudio-postest.spec.ts`) simulan la red con `page.route()`, como el resto de la suite: el flujo completo de E01 en postest y la regla de que los indicadores no inventan valores antes de cerrar. El backend real se verificó a mano en el navegador (sección 8).

## 8. Verificación manual en navegador

Con el backend y el frontend del stack de estudio:

- **Etapa 4:** un ejercicio postest de demostración para P01 se creó, se ejecutó tarea por tarea (6), se marcaron las informaciones y se cerró. La evaluación automática de las tareas de registro dio «incorrecta» porque no se declararon incidentes, como corresponde.
- **Etapa 6:** `/indicadores` mostró los valores agregados de las dos sesiones postest. D4 = 3 de 6 informaciones a tiempo = 50,00 %, que coincide con el cálculo a mano. El detalle de sesión y la exportación CSV respondieron.
- **Corrección de la etapa 6 encontrada en la prueba:** las sesiones de pretest cerradas antes de la etapa 6 no tenían resultado. Se corrigió con `recalcular_study_results`. Además, el mensaje «Todavía no hay sesiones cerradas» aparecía durante la carga; ahora muestra «Cargando…».
- Las sesiones demo de esta prueba se borraron con `purge_study_demo --confirmar`.

## 9. Decisiones y limitaciones

- **Previstas del avance:** ejercicios congelados × participantes activos × 2 fases. Confirmado por el usuario.
- **Exportaciones abiertas** a cualquier usuario autenticado. No incluyen claves de respuesta ni criterios, pero sí la evaluación automática y el motivo de corrección del observador.
- **Semillas no cargadas en el repositorio** (plan, sección 4.4): la integración de F-02 solo considera objetos que el participante declara como artefactos. Pendiente.
- **Vinculación participante–usuario** (el plan dice que cada participante entra con su propio usuario): no implementada. El analista ejecuta la sesión.
- **Cierre de sesión restringido a `admin`**: decisión propia, el plan no lo especifica.
- **`STUDY_MODULE_ENABLED` no se valida en producción** (`validate_production()`). Pendiente de decidir.
- **Coordenadas:** sin evaluación, porque E01 y E02 no las usan. La tolerancia de 100 m queda sin implementar.
- **Formato CSV:** separador decimal en punto, con BOM para Excel.
- **E2E con red simulada:** el flujo real se probó a mano, no con un backend real en Playwright.
- **Datos de la base local de pruebas:** las sesiones de pretest de la etapa 3 son datos de prueba de la captura, no de la investigación. No deben usarse para el análisis.

## 10. Seguridad y privacidad

- `.env.estudio` está en `.gitignore`. Nunca se commitea ni se imprimen sus valores.
- No se modifican `docker-compose.yml` ni la configuración de producción del proyecto principal.
- El proyecto principal (`osint-intel`, rama `main`) no se modificó. No hay merge ni push.
