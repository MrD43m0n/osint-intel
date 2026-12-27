# Módulo «Indicadores del estudio»

Módulo de la tesis que mide el proceso de comando y control con cuatro indicadores (D1 a D4), en un diseño preexperimental de un grupo con pretest (sin el sistema) y postest (con el sistema). Vive en la rama `feat/ejercicios-estudio`, en el worktree `osint-intel-estudio`, aislado del proyecto principal.

> **Datos de demostración.** Todo dato de demostración lleva `demo = true`, el participante `P99` con grado `DEMO`, y se borra con `purge_study_demo`. Las sesiones demo creadas desde la pantalla usan un participante real del estudio, pero también llevan `demo = true` y se purgan igual. Ningún dato demo es un resultado de la investigación.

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
| 7 | Demo, pruebas E2E, documentación | `e9c6efe` y anteriores |
| 8 | Ejercicios hechos en los módulos de la plataforma: escenario, captura y evaluación automáticas, panel flotante, 20 ejercicios y pantalla de revisión | `cb2ce64` en adelante |

## 3. Arquitectura

**Tablas** (prefijo `study_`, migraciones encadenadas hasta la cabeza `b8d2f4a6c913`):

- `study_exercise_templates`, `study_template_tasks`, `study_template_seed_records`, `study_template_required_records`, `study_template_required_infos`: catálogo versionado. Una plantilla congelada no se modifica.
- `study_participants`, `study_sessions`, `study_session_tasks`, `study_session_records`, `study_session_infos`: sesiones. Una sesión no anulada es única por (plantilla, versión, fase, participante), por índice parcial de PostgreSQL.
- `study_results`: un valor oficial por (plantilla, versión, fase). Se recalcula al cerrar, corregir y anular.

**Servicios** (`backend/app/services/`):

- `study_catalog.py`, `study_sessions.py`: catálogo y ciclo de vida de sesiones y tareas.
- `study_evaluation.py`: evaluación automática de tareas y de la integración de F-02.
- `study_indicators.py`: fórmulas puras D1 a D4, con `Decimal`.
- `study_results.py`: cálculo agregado, resumen, progreso y CSV.
- `study_scenario.py`: carga el escenario en los módulos al iniciar y lo retira al cerrar o anular.
- `study_capture.py`: middleware que registra las acciones del participante y sirve el escenario en las páginas de fuentes.
- `study_actions.py`: evalúa cada acción, los registros de F-02 y la disponibilidad de F-03.
- `study_demo.py`: siembra y purga de datos demo.

**Rutas** (bajo `/study`, autenticadas; las escrituras exigen `analyst` o superior, y las acciones del observador exigen `admin`):

- Catálogo: `GET /templates`, `GET /templates/{id}`, `POST /templates/{id}/freeze`, `POST /templates/{id}/new-version`.
- Participantes: `GET /participants`, `POST /participants`, `GET /participants/{codigo}/resumen`.
- Sesiones: `GET /sessions`, `POST /sessions`, `GET /sessions/{id}`, `POST /sessions/{id}/start`, `POST /sessions/{id}/manual`, `POST /sessions/{id}/close`, `POST /sessions/{id}/void`.
- Tareas e informaciones: `POST /sessions/{id}/tasks/{tid}/start|finish`, `POST /sessions/{id}/infos/{iid}/available|no-disponible`, `PATCH /sessions/{id}/tasks/{tid}/override`, `PATCH /sessions/{id}/records/{rid}/override`.
- Resultados: `GET /results/exercises`, `GET /results/summary`, `GET /results/progress`, `GET /results/sessions/{id}`.
- Exportación: `GET /export/ancho.csv`, `GET /export/largo.csv`, `GET /export/tareas.csv`.

**Frontend:** `StudyCapturePage` (`/estudio-captura`, pretest, observador), `StudyExecutionPage` (`/estudio-ejecutar`, postest), `StudyIndicatorsPage` (`/indicadores`), `StudyExercisesPage` (`/estudio-ejercicios`, revisión, expediente del pretest y congelado) y el panel flotante `StudyTaskPanel`, visible en todas las pantallas del participante. El menú solo muestra el módulo cuando `GET /study/status` responde `enabled: true`.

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

## 5. Cómo se hace un ejercicio del postest

1. El observador registra a la persona participante y la vincula a su usuario de la plataforma (rol `analyst`).
2. Crea el ejercicio en «Ejecutar ejercicio». Las sesiones reales exigen un ejercicio congelado.
3. El participante entra con su usuario. El panel flotante muestra el ejercicio; al pulsar «Iniciar ejercicio» el escenario aparece en los módulos.
4. Por cada tarea: «Iniciar tarea», leer la instrucción, hacerla en el módulo y pulsar «Terminé». Las consultas se responden en el panel.
5. El observador sigue el avance, corrige con motivo si hace falta y pulsa «Cerrar ejercicio». El escenario se retira y se calculan los indicadores.

**Qué registra el sistema, sin que nadie copie IDs:**

- **Tiempo (F-01).** Empieza con «Iniciar tarea». En registro y actualización termina a la hora de la **última acción válida guardada**, no al pulsar «Terminé». En las consultas termina al guardar la respuesta. Son horas del servidor.
- **«Terminé» sin ninguna acción** no cierra la tarea. La salida es «No pude completarla», con motivo.
- **Corrección.** Cada acción se compara con lo esperado: incidente, valor final, recurso, prioridad, responsable o alcance del SITREP. Las coordenadas admiten una tolerancia en km. Las respuestas numéricas admiten coma o punto.
- **F-02.** Un registro está integrado si exactamente un objeto de la sesión lo cumple. Un duplicado lo deja sin integrar.
- **F-03.** Minuto en que se guardó la evidencia, contado desde el inicio de la sesión. Sin evidencia al cerrar, no estuvo disponible.
- **Evidencia.** Al cerrar se guarda una copia; los objetos del escenario y los creados en la sesión se borran por su ID exacto.
- **Corrección del observador.** Exige motivo (mínimo 5 caracteres), queda en la bitácora y no borra la evaluación automática.

Las plantillas antiguas sin `accion` (E01 v1 y v2, E02 v1) conservan la evaluación por artefactos declarados.

### Los 20 ejercicios

E01 v3, E02 v2 y E03 a E20 v1. Lugares reales del Perú; hechos, fuentes y reportes ficticios. Todos tienen la misma estructura: 4 tareas de registro o actualización, 2 consultas, 4 registros requeridos y 3 informaciones con plazo, más datos distractores. Los módulos y las respuestas de cada uno se ven en «Ejercicios del estudio».

**Se entregan en `borrador`.** La persona investigadora revisa el contenido y los plazos de F-03 (son metodología de la tesis) y los congela. Congelar es definitivo.

### Pretest

«Ejercicios del estudio» → elegir ejercicio → «Imprimir expediente». Imprime el escenario, la información recibida, las tareas y las alternativas; no imprime respuestas, guías ni plazos. Los tiempos se cargan luego en «Captura de fichas».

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

### Para las sesiones reales

- **Usa la versión compilada del frontend**, no `npm run dev`. El límite de la API es de 120 peticiones por minuto y por usuario. Abrir el COP cuesta 21 en la versión compilada y cerca del doble en modo desarrollo; al superarlo la plataforma responde 429 y la tarea se retrasa.
- **Una sola sesión a la vez** por instalación: el escenario es común a todos los usuarios. El sistema rechaza una segunda.
- **Base sin datos ajenos.** El inicio se bloquea si hay incidentes, recursos o tareas que no son del estudio. El sistema no los borra.
- **Módulo activado:** `STUDY_MODULE_ENABLED=true`. Con el módulo apagado no se instala el middleware ni ninguna ruta, salvo `/study/status`.

```powershell
cd frontend; npm run build
```

```powershell
$env:VITE_API_TARGET = "http://127.0.0.1:8100"; npm run preview -- --port 3100 --strictPort --host 127.0.0.1
```

### Cambios visibles fuera del estudio

| Pantalla | Cambio |
|---|---|
| COP, detalle del incidente | Selector de severidad; el panel ya no se corta a la derecha |
| COP | Botón «Nuevo incidente» en la fila del título |
| Tareas | Selector opcional para vincular un incidente |
| Recursos | Carga su propia lista de incidentes |
| Analítica de Riesgo | Selector de incidente junto al campo del ID |

### Modificar un ejercicio

El cargador acepta `E05.json` o `E05_v2.json`, según la versión que contiene el archivo. Actualiza un borrador mientras no tenga sesiones; si solo son de demostración, bórralas con `purge_study_demo`. Uno congelado no cambia: se crea una versión nueva.

**Advertencia para pruebas:** `backend/tests/conftest.py` ejecuta `drop_all` sobre `DATABASE_URL`. Desde la etapa 8 rechaza cualquier base cuyo nombre no lleve la palabra `test` (p. ej. `osint_estudio_test`). Antes no lo hacía, y una ejecución vació la base local del estudio; se reconstruyó con las migraciones.

## 7. Pruebas

Resultado verificado al terminar la etapa 8:

| Suite | Resultado |
|---|---|
| Backend (`pytest tests`, módulo apagado como en la CI) | 831 pasan, 19 omitidas, 0 fallan |
| `ruff check .` | sin errores |
| Migración `b8d2f4a6c913` | subir, bajar y volver a subir: correcto |
| Frontend (`vitest run`) | 557 pasan en 55 archivos |
| `tsc -b`, `eslint .`, `vite build` | correctos |
| E2E (`playwright test`) | 16 pasan, 2 omitidas (ya omitidas en `events.spec.ts` antes de este módulo) |

`backend/tests/test_study_platform.py` resuelve los 20 ejercicios por la API real y exige 6 de 6 tareas correctas, D2 = 100 % y D4 = 100 %; otra prueba comprueba que una respuesta equivocada no se acepte.

Con el módulo encendido y una base sin tablas, 12 pruebas de las páginas de fuentes reciben 503: el middleware no puede saber si hay una sesión y no debe mezclar datos en vivo con un ejercicio. Las pruebas generales se ejecutan con el módulo apagado, que es el valor por defecto.

## 8. Verificación manual en navegador

Con el stack local y un usuario `analyst`, comparando los tiempos guardados con la hora de cada acción:

- **Completos, 6/6 correctas, D2 y D4 = 100 %:** E01 (SUTRAN, COP, Recursos), E07 (Bomberos, Riesgo, Recursos), E19 (Tsunamis/CNAT, Sismos, COP, Tareas) y E04 (Sismos, COP, SITREP).
- **Parcial:** E06 (Noticias y creación de un incidente), y luego anulado para comprobar que se retira el escenario.
- **Los demás** se resolvieron solo por la API, no a mano.

## 9. Decisiones y limitaciones

- **Previstas del avance:** ejercicios congelados × participantes activos × 2 fases. Confirmado por el usuario.
- **Exportaciones abiertas** a cualquier usuario autenticado. No incluyen claves de respuesta ni criterios, pero sí la evaluación automática y el motivo de corrección del observador.
- **Turnos.** Una sola sesión activa por instalación.
- **La instrucción se ve al pulsar «Iniciar tarea»**: el tiempo incluye leerla. En el pretest debe medirse igual.
- **Una unidad asignada no se puede reasignar** desde la pantalla: un error en esa tarea no tiene corrección. La guía lo advierte.
- **Alcances de SITREP y filtros no usados:** «Por Región», «Por Amenaza» y el filtro de región de Riesgo no se usan en los ejercicios porque hoy la pantalla no los aplica.
- **Avance:** solo cuenta la última versión congelada de cada ejercicio.
- **Cierre de sesión restringido a `admin`**: decisión propia, el plan no lo especifica.
- **`STUDY_MODULE_ENABLED` no se valida en producción** (`validate_production()`). Pendiente de decidir.
- **Formato CSV:** separador decimal en punto, con BOM para Excel.
- **E2E con red simulada.** Los 20 ejercicios se resuelven contra el backend real en `backend/tests/test_study_platform.py`.

## 10. Seguridad y privacidad

- `.env.estudio` está en `.gitignore`. Nunca se commitea ni se imprimen sus valores.
- No se modifican `docker-compose.yml` ni la configuración de producción del proyecto principal.
- El proyecto principal (`osint-intel`, rama `main`) no se modificó. No hay merge ni push.
