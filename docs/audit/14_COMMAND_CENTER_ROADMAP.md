# Roadmap: Centro de Comando / Sala Situacional — OSINT Intel

## 1. Resumen ejecutivo

Este documento define la hoja de ruta para evolucionar el dashboard actual de OSINT Intel hacia un Centro de Comando / Sala Situacional completo, capaz de soportar operaciones en tiempo real, múltiples pantallas, integración GIS y comunicación entre equipos. El dashboard actual ofrece mapas, alertas, eventos e indicadores de riesgo, pero carece de actualizaciones en tiempo real, soporte multi-pantalla e integraciones operacionales.

**Objetivo:** Transformar el dashboard en un centro de mando operacional para monitoreo y respuesta a incidentes en el contexto de inteligencia OSINT peruana.

## 2. Estado actual

### 2.1 Componentes del dashboard

| Componente | Función | Estado |
|---|---|---|
| Mapa de eventos | Visualización geográfica de eventos | Implementado |
| Panel de alertas | Lista de alertas con severidad | Implementado |
| Panel de eventos | Tabla de eventos recientes | Implementado |
| Indicadores de riesgo | KPIs y métricas de riesgo | Implementado |
| Dashboard de COP | Indicadores para Centros de Operaciones Policiales | Implementado |
| WebSocket manager | Conexión para actualizaciones | Implementado (básico) |

### 2.2 Frontend actual

| Aspecto | Tecnología | Estado |
|---|---|---|
| Framework | React 19 | Implementado |
| HTTP client | Axios | Implementado |
| WebSocket | WebSocket manager (custom) | Implementado (básico) |
| Grafos de riesgo | Grafos y relaciones | Implementado |
| Mapas | Componente de mapa | Implementado |
| Archivos TSX | 85 archivos | ~12,165 líneas (backend) + frontend |

### 2.3 Backend actual para dashboard

| Endpoint | Función | Método |
|---|---|---|
| `GET /api/dashboard/kpis` | KPIs del dashboard | GET |
| `GET /api/events/` | Lista de eventos | GET |
| `GET /api/alerts/` | Lista de alertas | GET |
| `GET /api/cop/kpis` | KPIs de COP | GET |
| `GET /admin/stats` | Estadísticas del sistema | GET |
| `GET /admin/pipeline-status` | Estado del pipeline | GET |
| WebSocket `/ws` | Notificaciones en tiempo real | WS |

### 3. Carencias detectadas

### 3.1 Sin actualizaciones en tiempo real

| Aspecto | Problema |
|---|---|
| WebSocket básico | Solo notificaciones simples, sin actualización selectiva |
| Sin suscripciones por topic | No se puede filtrar qué eventos recibir |
| Sin state synchronization | Frontend no sincroniza estado con backend en tiempo real |
| Sin heartbeat | No se verifica si la conexión WebSocket sigue activa |
| Sin reconexión automática | Si se pierde la conexión, no se reconecta |

### 3.2 Sin soporte multi-pantalla

| Aspecto | Problema |
|---|---|
| Sin layout persistente | Cada usuario configura su propio layout sin persistencia |
| Sin drag-and-drop | No se pueden reorganizar paneles libremente |
| Sin perfiles de pantalla | No hay configuraciones guardadas por tipo de operación |
| Sin sincronización entre pantallas | Cada pestaña opera independientemente |

### 3.3 Sin video wall

| Aspecto | Problema |
|---|---|
| Sin integración de video | No se puede mostrar feeds de video en el dashboard |
| Sin layout de video wall | No hay configuración para múltiples monitores |
| Sin distribución de contenido | No se puede distribuir contenido entre pantallas físicas |

### 3.4 Sin timeline de incidentes

| Aspecto | Problema |
|---|---|
| Sin línea de tiempo visual | No hay representación cronológica de incidentes |
| Sin correlación temporal | No se agrupan eventos relacionados por tiempo |
| Sin zoom temporal | No se puede hacer zoom en períodos específicos |
| Sin exportación de timeline | No se puede exportar la secuencia de eventos |

### 3.5 Sin tracking de recursos

| Aspecto | Problema |
|---|---|
| Sin mapa de recursos | No se visualizan unidades, equipos o personas |
| Sin estado de recursos | No se muestra disponibilidad en tiempo real |
| Sin asignación de recursos | No se puede asignar recursos a incidentes |
| Sin historial de recursos | No se rastrea uso histórico |

### 3.6 Sin integración de comunicaciones

| Aspecto | Problema |
|---|---|
| Sin chat integrado | No hay comunicación entre operadores dentro de la plataforma |
| Sin notificaciones push | Solo notificaciones in-app, sin push al navegador |
| Sin escalación automática | No se escalan alertas según severidad o tiempo |
| Sin integración con herramientas externas | Sin conexión a Slack, Teams, email |

## 4. Arquitectura propuesta

### 4.1 Arquitectura de componentes

```
┌──────────────────────────────────────────────────────────────┐
│                CENTRO DE COMANDO - ARQUITECTURA               │
├──────────────────────────────────────────────────────────────┤
│                                                              │
│  ┌─────────────────────────────────────────────────────────┐ │
│  │                    PRESENTATION LAYER                    │ │
│  │                                                          │ │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌─────────┐ │ │
│  │  │  Mapa    │  │ Timeline │  │ Alertas  │  │ Video   │ │ │
│  │  │  GIS     │  │ Incident │  │ Panel    │  │ Wall    │ │ │
│  │  └────┬─────┘  └────┬─────┘  └────┬─────┘  └────┬────┘ │ │
│  │       │              │              │              │      │ │
│  │  ┌────▼──────────────▼──────────────▼──────────────▼────┐ │ │
│  │  │            Layout Manager (drag-and-drop)            │ │ │
│  │  │            + Layout Persistence (localStorage/API)   │ │ │
│  │  └───────────────────────┬──────────────────────────────┘ │ │
│  └──────────────────────────┼──────────────────────────────┘ │
│                             │                                 │
│  ┌──────────────────────────▼──────────────────────────────┐ │
│  │                    STATE LAYER                           │ │
│  │                                                          │ │
│  │  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐   │ │
│  │  │ React Query  │  │ Zustand      │  │ WebSocket    │   │ │
│  │  │ (server state│  │ (client state│  │ Manager      │   │ │
│  │  │  + cache)    │  │  + UI state) │  │ (real-time)  │   │ │
│  │  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘   │ │
│  │         │                 │                  │           │ │
│  │  ┌──────▼─────────────────▼──────────────────▼───────┐   │ │
│  │  │           WebSocket Connection Manager             │   │ │
│  │  │  - Topic subscriptions (events, alerts, risks)    │   │ │
│  │  │  - Heartbeat + auto-reconnect                     │   │ │
│  │  │  - Message deduplication + ordering                │   │ │
│  │  └───────────────────────┬───────────────────────────┘   │ │
│  └──────────────────────────┼──────────────────────────────┘ │
│                             │                                 │
│  ┌──────────────────────────▼──────────────────────────────┐ │
│  │                    API LAYER                             │ │
│  │                                                          │ │
│  │  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐   │ │
│  │  │ REST API     │  │ WebSocket    │  │ GraphQL      │   │ │
│  │  │ (existing)   │  │ Gateway      │  │ (optional)   │   │ │
│  │  │              │  │              │  │              │   │ │
│  │  │ /api/events  │  │ /ws/events   │  │ /graphql     │   │ │
│  │  │ /api/alerts  │  │ /ws/alerts   │  │              │   │ │
│  │  │ /api/kpis    │  │ /ws/risks    │  │              │   │ │
│  │  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘   │ │
│  └─────────┼─────────────────┼─────────────────┼──────────┘ │
│            │                 │                 │             │
│  ┌─────────▼─────────────────▼─────────────────▼──────────┐ │
│  │                    EVENT BUS (Kafka)                    │ │
│  │                                                          │ │
│  │  Topics:                                                 │ │
│  │  - osint.events.new        (new events)                  │ │
│  │  - osint.alerts.new        (new alerts)                  │ │
│  │  - osint.risk.updates      (risk score changes)          │ │
│  │  - osint.pipeline.status   (pipeline health)             │ │
│  │  - osint.system.health     (system metrics)              │ │
│  └─────────────────────────────────────────────────────────┘ │
│                                                              │
└──────────────────────────────────────────────────────────────┘
```

### 4.2 WebSocket Gateway propuesto

```python
# app/websocket/gateway.py
from fastapi import WebSocket, WebSocketDisconnect
from typing import Dict, Set
import json
import asyncio

class CommandCenterGateway:
    def __init__(self):
        self.connections: Dict[str, Set[WebSocket]] = {}
        self.subscriptions: Dict[WebSocket, Set[str]] = {}
    
    async def connect(self, ws: WebSocket, topics: list[str]):
        await ws.accept()
        self.connections.setdefault("global", set()).add(ws)
        self.subscriptions[ws] = set(topics)
        
        for topic in topics:
            self.connections.setdefault(topic, set()).add(ws)
    
    async def disconnect(self, ws: WebSocket):
        for topic in self.subscriptions.get(ws, set()):
            self.connections.get(topic, set()).discard(ws)
        self.subscriptions.pop(ws, None)
        self.connections.get("global", set()).discard(ws)
    
    async def broadcast(self, topic: str, data: dict):
        message = json.dumps({"topic": topic, "data": data})
        dead = []
        
        for ws in self.connections.get(topic, set()):
            try:
                await ws.send_text(message)
            except WebSocketDisconnect:
                dead.append(ws)
        
        for ws in dead:
            await self.disconnect(ws)
    
    async def heartbeat(self):
        while True:
            await asyncio.sleep(30)
            dead = []
            for ws in self.connections.get("global", set()):
                try:
                    await ws.send_json({"type": "heartbeat"})
                except Exception:
                    dead.append(ws)
            for ws in dead:
                await self.disconnect(ws)
```

```typescript
// frontend/src/services/CommandCenterWS.ts
import { WebSocketManager } from './websocket-manager'

interface CommandCenterConfig {
  topics: string[]
  onEvent: (topic: string, data: any) => void
  onDisconnect?: () => void
  onReconnect?: () => void
}

export class CommandCenterWS {
  private ws: WebSocketManager
  private subscriptions: Set<string>
  private reconnectAttempts = 0
  private maxReconnectAttempts = 10
  private heartbeatInterval: NodeJS.Timeout | null = null

  constructor(private config: CommandCenterConfig) {
    this.ws = new WebSocketManager()
    this.subscriptions = new Set(config.topics)
  }

  connect() {
    this.ws.connect(`${import.meta.env.VITE_WS_URL}/ws/command-center`, {
      onMessage: (event) => {
        const { topic, data } = JSON.parse(event.data)
        
        if (topic === 'heartbeat') {
          this.reconnectAttempts = 0
          return
        }
        
        this.config.onEvent(topic, data)
      },
      onClose: () => {
        this.config.onDisconnect?.()
        this.attemptReconnect()
      }
    })
  }

  subscribe(topic: string) {
    this.subscriptions.add(topic)
    this.ws.send(JSON.stringify({ action: 'subscribe', topic }))
  }

  unsubscribe(topic: string) {
    this.subscriptions.delete(topic)
    this.ws.send(JSON.stringify({ action: 'unsubscribe', topic }))
  }

  private attemptReconnect() {
    if (this.reconnectAttempts >= this.maxReconnectAttempts) return
    
    const delay = Math.min(1000 * Math.pow(2, this.reconnectAttempts), 30000)
    this.reconnectAttempts++
    
    setTimeout(() => {
      this.config.onReconnect?.()
      this.connect()
    }, delay)
  }

  disconnect() {
    this.ws.disconnect()
    if (this.heartbeatInterval) {
      clearInterval(this.heartbeatInterval)
    }
  }
}
```

## 5. Roadmap por fases

### Fase 1: Tiempo Real + WebSocket (Meses 1-3)

#### Objetivo
Establecer la base de actualizaciones en tiempo real para que el dashboard refleje cambios del sistema sin necesidad de recarga.

#### Componentes

| Componente | Descripción | Esfuerzo |
|---|---|---|
| WebSocket Gateway | Conexión multiplexada por topics | 5 días |
| Topic subscriptions | Suscripción selectiva a eventos, alertas, riesgos | 3 días |
| Heartbeat + reconnect | Detección de conexión y reconexión automática | 2 días |
| State synchronization | Sincronización de estado entre cliente y servidor | 3 días |
| Event deduplication | Deduplicación de mensajes duplicados | 2 días |
| Real-time indicators | Indicadores visuales de conexión en tiempo real | 2 días |
| **Total Fase 1** | | **17 días** |

#### Entregables

- WebSocket Gateway con multiplexación por topics
- Frontend con suscripciones selectivas
- Heartbeat y reconexión automática con backoff exponencial
- Indicadores de estado de conexión
- Tests E2E para flujos de tiempo real

#### Dependencias
- Backend estable con endpoints existentes
- WebSocket manager actual funcional

### Fase 2: Multi-Pantalla + Video Wall (Meses 4-6)

#### Objetivo
Soportar configuraciones de pantalla para operadores con múltiples monitores y pantallas de video wall en centros de comando físicos.

#### Componentes

| Componente | Descripción | Esfuerzo |
|---|---|---|
| Layout Manager (drag-and-drop) | Reorganización libre de paneles | 5 días |
| Layout Persistence | Guardar/cargar layouts por usuario | 3 días |
| Multi-monitor detection | Detección de pantallas físicas | 2 días |
| Video Wall Layout | Configuración para video wall | 5 días |
| Panel Resize | Redimensión libre de paneles | 3 días |
| Panel Templates | Templates predefinidos por tipo de operación | 3 días |
| Full-screen Mode | Modo pantalla completa por panel | 1 día |
| **Total Fase 2** | | **22 días** |

#### Entregables

- Layout Manager con drag-and-drop (usando `react-grid-layout` o similar)
- Persistencia de layouts en backend y localStorage
- Detección de múltiples pantallas
- Configuración de video wall
- Templates: "Monitoreo General", "Incidente Activo", "Análisis", "Resumen Ejecutivo"

#### Dependencias
- Fase 1 completada (WebSocket funcional)
- Frontend estable con componentes modulares

### Fase 3: Timeline + Tracking de Recursos (Meses 7-9)

#### Objetivo
Visualizar incidentes en una línea de tiempo interactiva y rastrear recursos asignados a operaciones.

#### Componentes

| Componente | Descripción | Esfuerzo |
|---|---|---|
| Incident Timeline | Línea de tiempo visual de incidentes | 5 días |
| Temporal Zoom | Zoom en períodos específicos | 3 días |
| Event Correlation | Correlación temporal de eventos relacionados | 3 días |
| Timeline Export | Exportación de timeline (PDF, imagen) | 2 días |
| Resource Map | Mapa de recursos con ubicación en tiempo real | 4 días |
| Resource Status | Estado y disponibilidad de recursos | 3 días |
| Resource Assignment | Asignación de recursos a incidentes | 3 días |
| Resource History | Historial de uso de recursos | 2 días |
| **Total Fase 3** | | **25 días** |

#### Entregables

- Timeline interactiva con zoom y correlación
- Mapa de recursos con tracking en tiempo real
- Asignación y gestión de recursos
- Exportación de timeline
- Historial de recursos

#### Dependencias
- Fase 1 completada (datos en tiempo real)
- Fase 2 completada (layout multi-panel)
- Modelo de datos de recursos (nuevo)

### Fase 4: Comunicación + GIS (Meses 10-12)

#### Objetivo
Integrar comunicación entre operadores y funcionalidades GIS avanzadas para análisis geoespacial.

#### Componentes

| Componente | Descripción | Esfuerzo |
|---|---|---|
| In-app Chat | Chat entre operadores por incidente | 5 días |
| Notification System | Notificaciones push al navegador | 3 días |
| Alert Escalation | Escalación automática por severidad/tiempo | 3 días |
| External Integration | Integración con Slack/Teams/email | 5 días |
| GIS Advanced | Análisis geoespacial avanzado | 5 días |
| Geofencing | Alertas por zonas geográficas | 3 días |
| Route Planning | Planificación de rutas para recursos | 3 días |
| **Total Fase 4** | | **27 días** |

#### Entregables

- Chat integrado por incidente
- Notificaciones push (Web Push API)
- Escalación automática de alertas
- Integración con herramientas de comunicación externas
- Funcionalidades GIS: geofencing, rutas, análisis espacial

#### Dependencias
- Fase 1-3 completadas
- Infraestructura de push notifications
- API de servicios GIS externos

## 6. Stack tecnológico propuesto

### 6.1 Frontend

| Componente | Tecnología | Justificación |
|---|---|---|
| Layout Manager | `react-grid-layout` | Drag-and-drop, responsive |
| State Management | Zustand | Ligero, perfecto para real-time |
| Server State | React Query | Caching, deduplicación, revalidation |
| WebSocket | Custom + `socket.io-client` (opcional) | Multiplexación, reconexión |
| Timeline | `vis-timeline` o `d3.js` | Visualización temporal interactiva |
| Mapas GIS | `react-leaflet` + `leaflet` | Open-source, plugin ecosystem |
| Chat | `react-chat-components` o custom | Integración simple |
| Notifications | Web Push API + Service Worker | Push nativo del navegador |
| Video Wall | `electron` o `chromium kiosk mode` | Multi-display nativo |

### 6.2 Backend

| Componente | Tecnología | Justificación |
|---|---|---|
| WebSocket Gateway | FastAPI WebSocket + Redis Pub/Sub | Multiplexación, escalabilidad |
| Event Sourcing | Kafka (ya existe) | Timeline reconstruction |
| Real-time Events | Kafka → WebSocket bridge | Consumo de eventos del pipeline |
| GIS Backend | PostGIS (extensión PostgreSQL) | Geoespacial nativo |
| Chat Backend | Redis Pub/Sub + WebSocket | Baja latencia |
| Push Notifications | `pywebpush` + VAPID keys | Web Push estándar |
| Resource Tracking | PostgreSQL + PostGIS | Tracking geoespacial |

### 6.3 Infrastructure

| Componente | Tecnología | Justificación |
|---|---|---|
| Redis Pub/Sub | Redis 7 (ya existe) | WebSocket multiplexing |
| Kafka | Kafka 7.5 (ya existe) | Event streaming |
| PostgreSQL + PostGIS | PostgreSQL 15 + PostGIS | Geoespacial |
| Electron (video wall) | Electron | Multi-display |

## 7. Estimación total de esfuerzo

| Fase | Meses | Días de desarrollo | Dependencias |
|---|---|---|---|
| Fase 1: Tiempo Real | 1-3 | 17 días | Backend estable |
| Fase 2: Multi-Pantalla | 4-6 | 22 días | Fase 1 |
| Fase 3: Timeline + Resources | 7-9 | 25 días | Fase 1-2 |
| Fase 4: Communication + GIS | 10-12 | 27 días | Fase 1-3 |
| **Total** | **12 meses** | **91 días** | |

### Distribución por rol

| Rol | Fase 1 | Fase 2 | Fase 3 | Fase 4 | Total |
|---|---|---|---|---|---|
| Frontend Dev | 12 días | 17 días | 18 días | 18 días | 65 días |
| Backend Dev | 5 días | 5 días | 7 días | 9 días | 26 días |

## 8. Dependencias y prerequisites

| Prerequisite | Estado | Acción requerida |
|---|---|---|
| Backend estable | Parcial | Consolidar API endpoints |
| Deployment en producción | Pendiente | Necesario para testing real |
| Feedback de usuarios | Pendiente | Reunir requisitos con operadores |
| Infraestructura de video wall | Pendiente | Evaluar hardware disponible |
| Integración GIS | Pendiente | Evaluar servicios GIS disponibles |
| Licencias de herramientas | Pendiente | Evaluar costo de licencias |

## 9. Riesgos

| Riesgo | Probabilidad | Impacto | Mitigación |
|---|---|---|---|
| WebSocket no escala con muchos clientes | Media | Alto | Redis Pub/Sub como broker, horizontal scaling |
| Video wall requiere hardware específico | Alta | Medio | Usar Chromium kiosk mode (genérico) |
| GIS integration es compleja | Media | Alto | Empezar con Leaflet básico, evolucionar |
| Usuarios no adoptan nuevas features | Media | Alto | Involucrar usuarios desde Fase 1 |
| Performance de timeline con muchos eventos | Media | Medio | Virtual scrolling, paginación temporal |
| Seguridad de chat integrado | Baja | Alto | Autenticación end-to-end, rate limiting |

## 10. Prioridades

1. **Fase 1 (Tiempo Real):** Prioridad máxima — sin esto, las demás fases no tienen sentido
2. **Fase 2 (Multi-Pantalla):** Alta — necesaria para centros de comando físicos
3. **Fase 3 (Timeline):** Media — valiosa para análisis post-incidente
4. **Fase 4 (Comunicación):** Media — importante pero puede usar herramientas externas transicionalmente
