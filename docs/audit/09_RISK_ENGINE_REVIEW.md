# Revisión Técnica del Motor de Riesgo

**Código:** 09
**Fecha:** 2026-07-19
**Clasificación:** Confidencial — Uso interno
**Estado:** Revisión completa
**Componente analizado:** `backend/app/services/risk_engine_v2.py`
**Versión del motor:** `RISK_ENGINE_VERSION = "2.3.0"`

---

## Índice

1. [Resumen Ejecutivo](#1-resumen-ejecutivo)
2. [Arquitectura y Flujo de Datos](#2-arquitectura-y-flujo-de-datos)
3. [Descripción del Algoritmo](#3-descripción-del-algoritmo)
4. [Parámetros de Configuración](#4-parámetros-de-configuración)
5. [Fortalezas](#5-fortalezas)
6. [Debilidades y Gaps Identificados](#6-debilidades-y-gaps-identificados)
7. [Evaluación de Rendimiento](#7-evaluación-de-rendimiento)
8. [Recomendaciones de Mejora](#8-recomendaciones-de-mejora)
9. [Calificación de Madurez](#9-calificación-de-madurez)

---

## 1. Resumen Ejecutivo

El motor de riesgo del sistema OSINT Intel (`backend/app/services/risk_engine_v2.py`, versión `2.3.0`) es el componente encargado de asignar un score de riesgo numérico a cada evento de inteligencia procesado por la plataforma. Opera como consumidor del topic Kafka `nlp_results` y produce resultados en `risk_results`, integrándose en el pipeline de procesamiento junto con los consumidores de NLP y de eventos.

El motor combina cinco factores de riesgo mediante un sistema de pesos configurables: tipo de evento, ubicación geográfica, cantidad de menciones, detección de picos de actividad (*spike detection*) y similitud de embeddings con eventos históricos almacenados en PostgreSQL con pgvector. El sistema emplea modelos de NLP (spaCy `es_core_news_sm`) y de embeddings (`all-MiniLM-L6-v2` de sentence-transformers) para la extracción de entidades y la comparación semántica.

**Veredicto general:** El motor es funcionalmente completo como prototipo o piloto. Demuestra una arquitectura bien fundamentada con pipeline Kafka, trazabilidad de traces, métricas instrumentadas y almacenamiento de embeddings persistente. Sin embargo, carece de mecanismos críticos para producción: no tiene sistema de A/B testing para validar umbrales, no dispone de calibración de scores contra datos etiquetados, no rastrea falsos positivos/negativos, y el versionado del modelo se limita a un string sin vinculación a artifacts reproducibles. No está listo para despliegue en entorno productivo sin las mejoras detalladas en la sección 8.

---

## 2. Arquitectura y Flujo de Datos

### 2.1 Diagrama de Pipeline Completo

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                   PIPELINE DE PROCESAMIENTO OSINT INTEL v2.3.0                 │
└─────────────────────────────────────────────────────────────────────────────────┘

 ┌───────────┐    ┌──────────────┐    ┌──────────────┐    ┌──────────────┐    ┌──────────────┐
 │  FUENTES  │    │              │    │              │    │              │    │              │
 │   OSINT   │───▶│  INGESTION   │───▶│   NLP        │───▶│   EVENT      │───▶│    RISK      │
 │           │    │              │    │  CONSUMER    │    │  CONSUMER    │    │   ENGINE     │
 └───────────┘    └──────────────┘    └──────────────┘    └──────────────┘    └──────────────┘
                        │                   │                   │                   │
                        │                   │                   │                   │
                  ┌─────▼─────┐      ┌──────▼──────┐    ┌──────▼──────┐    ┌──────▼──────┐
                  │raw_items  │      │nlp_results  │    │event_results│    │risk_results │
                  │  (topic)  │      │  (topic)    │    │  (topic)    │    │  (topic)    │
                  └───────────┘      └─────────────┘    └─────────────┘    └─────────────┘
                                          │                   │                   │
                                    ┌─────▼─────┐      ┌──────▼──────┐    ┌──────▼──────┐
                                    │   spaCy   │      │   Dedup +   │    │ PostgreSQL  │
                                    │  NER +    │      │   Storage   │    │  + pgvector │
                                    │   emb.    │      │             │    │             │
                                    │  (es_core │      │ Content     │    │ Composite   │
                                    │  _news_sm)│      │   Hash      │    │   Index     │
                                    └───────────┘      └─────────────┘    │ idx_events  │
                                    │                   │                 │ _spike_risk │
                              ┌─────▼─────┐            │                 └─────────────┘
                              │ sentence  │            │                       │
                              │transformers│           │                 ┌─────▼─────┐
                              │MiniLM-L6  │            │                 │  Score    │
                              │  -v2      │            │                 │  Output   │
                              └───────────┘            │                 └───────────┘

 ═══════════════════════════════════════════════════════════════════════════════
  Cada stage propaga TRACE_ID y reporta métricas vía MetricsCollector
 ═══════════════════════════════════════════════════════════════════════════════
```

### 2.2 Propagación del Trace ID

Cada mensaje que transita por el pipeline lleva un identificador único de traza (`trace_id`) que se propaga desde la ingestión hasta el cálculo de riesgo. Esto permite:

- Auditoría completa del ciclo de vida de un evento.
- Correlación entre los diferentes stages del pipeline.
- Diagnóstico de latencia por etapa.
- Reproducción de escenarios para pruebas.

### 2.3 Métricas por Stage

El `MetricsCollector` se invoca en cada etapa del pipeline, registrando:

- Conteo de mensajes procesados por topic y stage.
- Latencia de procesamiento por mensaje.
- Tasa de errores por consumer.
- Distribución de scores de riesgo generados.
- Conteo de spikes detectados.

### 2.4 Integridad de Datos

Cada evento almacena un `content_hash` que permite verificar la integridad del contenido a lo largo del pipeline. Si el hash no coincide entre etapas, se detecta corrupción o manipulación del dato.

---

## 3. Descripción del Algoritmo

### 3.1 Factores de Riesgo

El motor calcula un score compuesto a partir de cinco factores independientes:

#### Factor 1: Tipo de Evento (peso configurable)

Cada tipo de evento OSINT tiene un peso predefinido que refleja su criticidad inherente:

| Tipo de Evento           | Peso Relativo | Justificación                                    |
|--------------------------|---------------|--------------------------------------------------|
| Alerta de seguridad      | Alto          | Requiere atención inmediata                       |
| Mención en redes sociales| Medio         | Volumen alto, señal ruidosa                      |
| Reporte de OSINT         | Alto-Medio    | Depende de la fuente                             |
| Actualización de threat  | Alto          | Indicador directo de amenaza                     |
| Evento genérico          | Bajo          | Ruido base                                       |

#### Factor 2: Ubicación Geográfica

Se evalúa la relevancia geográfica del evento en función de la configuración de zonas de interés del sistema. Eventos que ocurren en zonas configuradas como prioritarias reciben un puntaje mayor. La ubicación se extrae mediante NER geográfico (entidades `LOC` y `GPE` del modelo spaCy).

#### Factor 3: Cantidad de Menciones

El volumen de menciones asociadas a un evento es un indicador de propagación y relevancia. Se aplica una función de normalización (logarítmica o lineal configurable) para evitar que eventos con volumen masivo destruyan la escala del score.

#### Factor 4: Detección de Picos (*Spike Detection*)

Este es uno de los componentes más relevantes del motor. Detecta anomalías en la frecuencia de eventos comparando una ventana reciente contra una línea base:

```
┌─────────────────────────────────────────────────────────────────┐
│                   SPIKE DETECTION ALGORITHM                     │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  Ventana actual (V):  SPIKE_WINDOW_HOURS = 1 hora               │
│  Línea base (B):      SPIKE_BASELINE_HOURS = 6 horas            │
│  Umbral:              SPIKE_THRESHOLD = 0.6                     │
│                                                                 │
│  Promedio V = count(V) / SPIKE_WINDOW_HOURS                     │
│  Promedio B = count(B) / SPIKE_BASELINE_HOURS                   │
│                                                                 │
│  Ratio = Promedio V / Promedio B                                │
│                                                                 │
│  Si Ratio > SPIKE_THRESHOLD:                                    │
│      is_spike = True                                            │
│      risk_boost = f(Ratio)  // factor multiplicativo             │
│                                                                 │
│  Almacenamiento:                                                │
│  - Campo is_spike en tabla events                               │
│  - Índice compuesto: idx_events_spike_risk(is_spike, risk_score)│
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

El `SPIKE_THRESHOLD` de 0.6 indica que se considera pico cuando la actividad en la última hora supera el 60% de la actividad promedio de las últimas 6 horas. Este umbral está calibrado para contextos de alta volatilidad informativa.

#### Factor 5: Similitud de Embeddings con Eventos Históricos

El motor compara el embedding del evento actual contra embeddings de eventos históricos almacenados en PostgreSQL con pgvector:

```
┌─────────────────────────────────────────────────────────────────┐
│              EMBEDDING SIMILARITY ALGORITHM                      │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  Modelo: all-MiniLM-L6-v2 (sentence-transformers)               │
│  Dimensión: 384                                                 │
│  Umbral: EMBEDDING_SIMILARITY_THRESHOLD = 0.78                  │
│  Almacén: PostgreSQL + pgvector                                  │
│                                                                 │
│  1. Generar embedding del evento actual (e_curr)                │
│  2. Consultar pgvector:                                         │
│     SELECT event_id, embedding <=> e_curr AS distance           │
│     FROM event_embeddings                                       │
│     ORDER BY distance ASC                                       │
│     LIMIT 10                                                   │
│  3. Para cada vecino encontrado:                                │
│     similarity = 1.0 - distance                                │
│  4. Si max(similarity) > EMBEDDING_SIMILARITY_THRESHOLD:        │
│      - Evento tiene alta similitud con evento histórico         │
│      - Factor de riesgo incrementado proporcionalmente          │
│      - Permite detectar patrones recurrentes o escalada         │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### 3.2 Fórmula de Score Compuesto

El score final se calcula como una suma ponderada:

```
RISK_SCORE = (W_event_type × F_event_type)
           + (W_location × F_location)
           + (W_mentions × F_mentions)
           + (W_spike × F_spike)
           + (W_embedding × F_embedding)

Donde:
  W_* = pesos configurables (suman 1.0)
  F_* = factor normalizado en rango [0.0, 1.0]
```

### 3.3 Clasificación por Umbrales

El score resultante se clasifica según los siguientes umbrales:

```
┌──────────────────────────────────────────────────────────┐
│               CLASIFICACIÓN DE RIESGO                     │
├──────────────┬───────────────────────────────────────────┤
│  Score Range │  Nivel       │  Acción                    │
├──────────────┼───────────────────────────────────────────┤
│  0.0 — 0.3  │  BAJO        │  Log, monitoreo pasivo     │
│  0.3 — 0.6  │  MEDIO       │  Alerta al analista        │
│  0.6 — 0.8  │  ALTO        │  Alerta prioritaria        │
│  0.8 — 1.0  │  CRÍTICO     │  Escalación inmediata      │
└──────────────┴───────────────────────────────────────────┘
```

Valores exactos: `RISK_THRESHOLD_LOW=0.3`, `RISK_THRESHOLD_MEDIUM=0.6`, `RISK_THRESHOLD_HIGH=0.8`.

---

## 4. Parámetros de Configuración

### 4.1 Parámetros de Clasificación

| Parámetro                | Valor   | Descripción                                             | Impacto                                                        |
|--------------------------|---------|---------------------------------------------------------|----------------------------------------------------------------|
| `RISK_THRESHOLD_LOW`     | 0.3     | Umbral inferior para clasificación de riesgo bajo       | Por debajo de este valor, los eventos se consideran informativos sin acción requerida |
| `RISK_THRESHOLD_MEDIUM`  | 0.6     | Umbral para transición a riesgo medio                   | Define la frontera entre monitoreo pasivo y alertas activas    |
| `RISK_THRESHOLD_HIGH`    | 0.8     | Umbral para clasificación de riesgo alto y crítico      | Eventos por encima activan protocolos de escalación             |

### 4.2 Parámetros de Detección de Picos

| Parámetro                 | Valor | Descripción                                             | Impacto                                                        |
|---------------------------|-------|---------------------------------------------------------|----------------------------------------------------------------|
| `SPIKE_WINDOW_HOURS`      | 1     | Ventana de tiempo reciente para medir actividad actual  | Ventanas más cortas = mayor sensibilidad a ráfagas, pero más falsos positivos |
| `SPIKE_BASELINE_HOURS`    | 6     | Ventana de referencia para calcular la línea base       | Líneas base más largas = más estables pero responden más lento a cambios de tendencia |
| `SPIKE_THRESHOLD`         | 0.6   | Ratio mínimo para considerar un evento como pico        | Valores más bajos = más picos detectados; más altos = solo eventos muy extremos |

### 4.3 Parámetros de Embeddings

| Parámetro                        | Valor           | Descripción                                              | Impacto                                                        |
|----------------------------------|-----------------|----------------------------------------------------------|----------------------------------------------------------------|
| `EMBEDDING_SIMILARITY_THRESHOLD` | 0.78            | Similitud mínima para considerar relevante un match       | Más alto = solo matches muy precisos pero puede perder patrones sutiles |
| Modelo                           | all-MiniLM-L6-v2 | Modelo de sentence-transformers para generación de emb. | Buen balance calidad/velocidad; no optimizado para español     |
| Modelo spaCy                     | es_core_news_sm | Modelo NER para extracción de entidades                  | Modelo pequeño, precisión limitada para entidades complejas    |

### 4.4 Infraestructura

| Componente           | Tecnología                   | Descripción                                               |
|----------------------|------------------------------|-----------------------------------------------------------|
| Message Broker       | Apache Kafka                 | Topics: `raw_items`, `nlp_results`, `event_results`, `risk_results` |
| Vector Store         | PostgreSQL + pgvector        | Almacenamiento de embeddings con búsqueda por cosine distance |
| NLP                  | spaCy (es_core_news_sm)      | Named Entity Recognition y procesamiento de texto         |
| Embeddings           | sentence-transformers        | all-MiniLM-L6-v2, dimensión 384                          |
| Métricas             | MetricsCollector             | Instrumentación centralizada del pipeline                 |
| Índice               | idx_events_spike_risk        | Índice compuesto en events(is_spike, risk_score)          |

---

## 5. Fortalezas

### 5.1 Detección de Picos con Línea Base Dinámica

La implementación de spike detection con ventana reciente vs. línea base configurable es una fortaleza significativa. El uso de ratios en lugar de umbrales absolutos permite adaptarse a la variabilidad natural del volumen de eventos OSINT. El índice compuesto `idx_events_spike_risk` en la tabla `events` optimiza las consultas de picos activos.

### 5.2 Búsqueda Semántica con Embeddings

La integración de sentence-transformers con pgvector permite detección de patrones que van más allá del matching por palabras clave. La similitud semántica captura relaciones conceptuales que los sistemas basados en reglas pierden. La elección de `all-MiniLM-L6-v2` ofrece un buen balance entre calidad de representación y costo computacional.

### 5.3 Pipeline Kafka con Trazabilidad Completa

La propagación del trace ID a lo largo de toda la cadena de procesamiento es una práctica excelente. Permite reconstruir el ciclo de vida completo de cualquier evento, desde su ingesta hasta el cálculo de riesgo, facilitando debugging y auditoría.

### 5.4 Instrumentación de Métricas

El uso centralizado de `MetricsCollector` en todas las etapas del pipeline proporciona visibilidad operacional completa: throughput, latencia, errores y distribución de scores. Esta instrumentación es fundamental para detectar degradaciones y planificar capacity.

### 5.5 Versionado del Motor

La existencia de `RISK_ENGINE_VERSION = "2.3.0"` demuestra disciplina de versionado. Permite correlacionar resultados de scoring con la versión del algoritmo que los produjo, habilitando comparaciones históricas y rollback informado.

### 5.6 Integridad de Contenido

El uso de `content_hash` en los eventos proporciona verificación de integridad a lo largo del pipeline, detectando corrupción accidental o manipulación deliberada del contenido.

### 5.7 NER con spaCy para Lenguaje Español

La elección de `es_core_news_sm` para procesamiento en español es apropiada para el dominio OSINT en contexto hispanoamericano, permitiendo extracción de entidades geográficas, organizacionales y de personas directamente del texto original.

---

## 6. Debilidades y Gaps Identificados

### 6.1 Ausencia de A/B Testing para Umbrales

**Severidad: Alta**

No existe ningún mecanismo para validar experimentalmente los valores de los umbrales (`RISK_THRESHOLD_LOW=0.3`, `RISK_THRESHOLD_MEDIUM=0.6`, `RISK_THRESHOLD_HIGH=0.8`). Estos valores parecen haber sido establecidos por juicio de experto sin respaldo empírico. Sin A/B testing:

- No se puede determinar si el umbral de 0.6 para riesgo medio produce demasiadas alertas (alert fatigue) o no detecta amenazas reales.
- No hay forma de comparar el rendimiento entre diferentes configuraciones de umbrales.
- Los ajustes se realizan de forma ad-hoc, incrementando el riesgo de regresiones silenciosas.

### 6.2 Sin Versionado Reproducible del Modelo

**Severidad: Alta**

Si bien `RISK_ENGINE_VERSION = "2.3.0"` versiona el código del motor, no versiona:

- El modelo de spaCy utilizado (solo se especifica `es_core_news_sm`, sin versión exacta del paquete).
- El modelo de sentence-transformers (`all-MiniLM-L6-v2`, sin hash o versión pinned).
- Los pesos de los factores de riesgo.
- La configuración de umbrales.

Esto significa que ejecutar la versión 2.3.0 en dos momentos distintos podría producir resultados diferentes si las dependencias se actualizaron.

### 6.3 Sin Calibración de Scores

**Severidad: Alta**

Los scores de riesgo no están calibrados contra un dataset etiquetado con eventos reales clasificados por analistas. Esto implica que:

- Un score de 0.7 no tiene una interpretación probabilística precisa (no significa "70% de probabilidad de que sea un evento de alto riesgo").
- Los pesos de los factores son arbitrarios y no optimizados contra datos reales.
- No hay garantía de que la escala sea monotónica en su capacidad predictiva.

### 6.4 Sin Rastreo de Falsos Positivos/Negativos

**Severidad: Alta**

No existe un ciclo de retroalimentación (*feedback loop*) donde los analistas puedan marcar alertas como falsos positivos o falsos negativos. Sin estos datos:

- Imposible calcular precisión, recall o F1-score del motor.
- Imposible identificar qué factores contribuyen más a errores.
- Imposible medir la mejora real de cualquier cambio al algoritmo.

### 6.5 Limitaciones del Modelo NER

**Severidad: Media**

`es_core_news_sm` es el modelo más pequeño de spaCy para español. Sus limitaciones conocidas incluyen:

- Baja precisión para entidades compuestas (nombres de organizaciones largas, direcciones).
- Sin reconocimiento de eventos o relaciones entre entidades.
- Sin capacidad de NER personalizado para dominios específicos OSINT (aliases, handles de redes sociales, indicadores TTP).

### 6.6 Embeddings en Español con Modelo Multilingüe

**Severidad: Media**

`all-MiniLM-L6-v2` es un modelo multilingüe. Si bien funciona razonablemente para español, existen modelos optimizados para español que podrían producir representaciones semánticas de mayor calidad, como `paraphrase-multilingual-MiniLM-L12-v2` o modelos específicos como `hiiamsid/sentence_similarity_spanish_es`.

### 6.7 Sin Evaluación de Latencia del Motor

**Severidad: Media**

No hay métricas publicadas o tests de carga que evalúen el comportamiento del motor bajo alta concurrencia. La búsqueda de embeddings en pgvector puede degradarse significativamente con volúmenes altos si no se configuran índices HNSW adecuados.

### 6.8 Sin Mecanismo de Degradación Controlada

**Severidad: Media**

Si pgvector o el modelo de embeddings fallan, no hay un fallback documentado. El motor debería poder operar en un modo degradado usando solo los otros cuatro factores de riesgo, pero no está claro que esto esté implementado.

### 6.9 Umbrales Estáticos sin Adaptación

**Severidad: Baja**

Los umbrales son fijos y no se adaptan a cambios en el volumen de eventos, estacionalidad o cambios en las fuentes OSINT. Un sistema de umbrales adaptativos basado en percentiles históricos podría reducir significativamente los falsos positivos.

### 6.10 Sin Monitoreo de Drift del Modelo

**Severidad: Baja**

No hay mecanismo para detectar si la distribución de los embeddings cambia con el tiempo (*concept drift*), lo que haría que las comparaciones de similitud pierdan relevancia.

---

## 7. Evaluación de Rendimiento

### 7.1 Complejidad Computacional

| Operación               | Complejidad                          | Cuello de Botella Potencial              |
|-------------------------|--------------------------------------|-------------------------------------------|
| Score compuesto         | O(1) — cálculo directo               | Ninguno                                   |
| Spike detection         | O(1) — consultas indexadas           | Tabla events sin índices temporales       |
| Búsqueda de embeddings  | O(log n) — HNSW / IVFFlat en pgvector| Crecimiento del dataset embeddings        |
| NER + Embedding         | O(n) — por token del documento       | Documentos muy largos                     |

### 7.2 Consideraciones de Escalabilidad

- **Kafka:** El pipeline está bien diseñado para escalar horizontalmente mediante la adición de consumidores adicionales por topic. Los consumer groups de Kafka manejan la partición natural del trabajo.
- **pgvector:** A medida que el número de eventos con embeddings crece, las búsquedas de vecinos más cercanos pueden degradarse. Se recomienda monitorear el tamaño de la tabla y configurar índices HNSW con parámetros apropiados.
- **spaCy:** El modelo `es_core_news_sm` es ligero (~12MB) y rápido para inferencia, adecuado para alto throughput.
- **sentence-transformers:** `all-MiniLM-L6-v2` es eficiente en CPU, generando embeddings de ~384 dimensiones en tiempo sub-segundo por documento promedio.

### 7.3 Impacto del Índice Compuesto

El índice `idx_events_spike_risk` sobre `(is_spike, risk_score)` es una optimización acertada. Permite:

- Filtrar rápidamente eventos marcados como spike con alto riesgo.
- Soportar consultas de dashboard que muestran spikes activos ordenados por riesgo.
- Mantener rendimiento aceptable incluso con millones de eventos.

Sin embargo, debería evaluarse si se necesitan índices adicionales para consultas temporales (rango de fechas + spike + risk_score).

---

## 8. Recomendaciones de Mejora

### 8.1 Prioridad Crítica (implementar antes de producción)

#### R1: Implementar Feedback Loop de Analistas

Crear un mecanismo donde los analistas puedan marcar alertas como:
- **Verdadero positivo:** Alerta correcta, evento confirmado como riesgo real.
- **Falso positivo:** Alerta innecesaria, evento no representaba riesgo real.
- **Falso negativo:** Evento de riesgo que no generó alerta.
- **Inconcluso:** No se pudo determinar.

Almacenar estas clasificaciones y usarlas para:
- Calcular métricas de rendimiento (precisión, recall, F1).
- Entrenar y calibrar los pesos del motor de riesgo.
- Detectar degradación temporal del rendimiento.

#### R2: Calibración de Scores con Datos Etiquetados

Recopilar un dataset de al menos 500-1000 eventos etiquetados por analistas expertos. Usar estos datos para:
- Validar que los scores del motor correlacionan con el riesgo real.
- Optimizar los pesos de los factores usando regresión logística u otro método de calibración.
- Establecer umbrales basados en F1-score óptimo en lugar de valores arbitrarios.

#### R3: Versionado Reproducible Completo

Implementar un registro de configuración que capture:
- Versión exacta del modelo spaCy (con hash del paquete).
- Versión exacta de sentence-transformers y del modelo.
- Valores de todos los pesos y umbrales.
- Hash del código fuente del motor.

Almacenar este registro junto con cada ejecución para garantizar reproducibilidad.

### 8.2 Prioridad Alta (implementar antes de escalar)

#### R4: Sistema de A/B Testing

Implementar un sistema que permita ejecutar simultáneamente dos versiones del motor con diferentes configuraciones y comparar sus resultados. Esto habilita:
- Validación empírica de umbrales.
- Comparación de modelos de embeddings.
- Evaluación de nuevos factores de riesgo sin riesgo de regresión.

#### R5: Evaluación de Modelos de Embeddings Alternativos

Realizar benchmark comparativo entre:
- `all-MiniLM-L6-v2` (actual)
- `paraphrase-multilingual-MiniLM-L12-v2`
- `hiiamsid/sentence_similarity_spanish_es`
- Modelos más recientes disponibles al momento de la evaluación

Usar el dataset etiquetado (R2) para evaluar cuál modelo produce mejor separación entre eventos de alto y bajo riesgo.

#### R6: Degradación Controlada

Implementar un fallback en caso de fallo del componente de embeddings:
- Si pgvector o sentence-transformers fallan, calcular el score usando solo los otros cuatro factores.
- Escalar el peso de los factores disponibles proporcionalmente.
- Registrar el evento de degradación con métricas claras.

### 8.3 Prioridad Media (mejoras iterativas)

#### R7: Umbrales Adaptativos

Implementar cálculo de umbrales basado en percentiles del score histórico reciente:
- En lugar de umbrales fijos, usar el percentil 75 como `RISK_THRESHOLD_MEDIUM` del rolling window.
- Reducir significativamente falsos positivos en periodos de alta actividad.

#### R8: Monitoreo de Drift de Embeddings

Implementar un job periódico que:
- Calcule la distribución de similitudes entre embeddings recientes y el corpus histórico.
- Detecte shifts significativos que indiquen concept drift.
- Genere alertas cuando el drift supere un umbral configurable.

#### R9: NER Mejorado para Dominio OSINT

Evaluar la personalización de spaCy con entrenamiento custom para:
- Reconocimiento de aliases y handles de redes sociales.
- Extracción de indicadores TTP (MITRE ATT&CK).
- Entidades compuestas específicas del dominio OSINT.

#### R10: Tests de Carga y Benchmarking

Ejecutar tests de rendimiento con volúmenes crecientes de eventos:
- Medir latencia P50, P95, P99 del motor completo.
- Identificar el punto de saturación de pgvector.
- Establecer SLAs de rendimiento documentados.

---

## 9. Calificación de Madurez

### Nivel Asignado: **Funcional / Piloto**

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                    ESCALA DE MADUREZ DEL MOTOR DE RIESGO                    │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  [1] Investigación     [2] Prototipo     [3] Piloto      [4] Producción   │
│       │                    │                  │                 │           │
│       └───── Teoría y      └── Código         └── Funciona     └── Operable│
│              diseños            funcional         en escenarios    y confiable│
│              en papel           limitado          reales                          │
│                                                                              │
│  ◆ ACTUAL: [3] FUNCIONAL / PILOTO                                          │
│                                                                             │
│  Justificación:                                                             │
│  ✓ Pipeline completo implementado y funcional                              │
│  ✓ Detección de spikes con línea base                                      │
│  ✓ Búsqueda semántica con embeddings + pgvector                            │
│  ✓ Métricas instrumentadas                                                │
│  ✓ Trazabilidad completa del pipeline                                      │
│  ✓ Integridad verificable con content_hash                                │
│  ✗ Sin feedback loop de analistas                                          │
│  ✗ Sin calibración contra datos etiquetados                               │
│  ✗ Sin A/B testing para validación empírica                               │
│  ✗ Sin métricas de precisión/recall/F1                                    │
│  ✗ Sin versionado reproducible completo                                   │
│  ✗ Sin tests de carga documentados                                        │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Justificación Detallada

El motor ha superado la fase de prototipo: tiene una implementación completa, funcional, con infraestructura de soporte (Kafka, pgvector, métricas, trazabilidad). Puede procesar eventos reales y generar scores de riesgo.

Sin embargo, **no está calificado para producción** porque:

1. **No hay validación empírica** de que los scores producidos correlacionan con el riesgo real. Los pesos y umbrales son hipótesis no verificadas.
2. **No hay observabilidad de la calidad** del output. Sin false positive tracking, es imposible saber si el motor está generando más ruido que señal.
3. **No hay reproducibilidad garantizada.** La misma versión puede producir resultados diferentes si las dependencias se actualizaron.
4. **No hay mecanismo de mejora continua.** Sin feedback loop, el motor no puede aprender de sus errores ni adaptarse a cambios en el landscape de amenazas.

**Transición a Producción requeriría:**
- Completar R1 (feedback loop), R2 (calibración) y R3 (versionado reproducible).
- Validar con dataset etiquetado que el F1-score del motor supera un umbral aceptable (≥ 0.75).
- Ejecutar tests de carga (R10) y establecer SLAs de rendimiento.
- Documentar procedure de rollback y degradación controlada.

---

*Documento generado como parte de la auditoría técnica del sistema OSINT Intel. Para consultas sobre este documento, contactar al equipo de seguridad.*
