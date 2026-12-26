import { create } from "zustand"
import { useAuthStore } from "./useAuthStore"
import { useCopStore } from "./useCopStore"
import { useRiskStore } from "./useRiskStore"
import { useResourceStore } from "./useResourceStore"

// Nombres exactos que emite el backend (cop_service._broadcast_ws, c2_enhanced, risk_engine). Antes el
// store esperaba nombres como "incident.created" que nadie emitía, así que casi ningún evento actualizaba
// la pantalla (PR-77).
type WsEventType =
  | "ping"
  | "new_incident"
  | "incident_updated"
  | "incident_deleted"
  | "resource_updated"
  | "resource.status_changed"
  | "layer_update"
  | "geofence_update"
  | "decision.created"
  | "task.assigned"
  | "new_alert"
  | "risk.updated"

interface WsEvent {
  type: WsEventType
  // COP: los campos van en `data`. new_alert: van en la raíz del mensaje.
  data?: Record<string, unknown>
  timestamp?: string
  [key: string]: unknown
}

interface WsState {
  connected: boolean
  lastEvent: WsEvent | null
  eventLog: WsEvent[]
  reconnectAttempts: number
  connect: () => void
  disconnect: () => void
}

let ws: WebSocket | null = null
let reconnectTimer: ReturnType<typeof setTimeout> | null = null
const MAX_RECONNECT_DELAY = 30000

function handleWsMessage(event: MessageEvent) {
  try {
    const msg: WsEvent = JSON.parse(event.data)
    // Keepalive del backend (heartbeat, PR-25): no es un evento; no debe ensuciar el registro.
    if (msg.type === "ping") return
    const state = useWebSocketStore.getState()
    useWebSocketStore.setState({
      lastEvent: msg,
      eventLog: [msg, ...state.eventLog].slice(0, 100),
    })

    // Dispatch to relevant stores based on event type
    switch (msg.type) {
      case "new_incident":
      case "incident_updated":
      case "incident_deleted":
        useCopStore.getState().fetchIncidents()
        useCopStore.getState().fetchKpis()
        break
      case "resource_updated":
      case "resource.status_changed":
        useCopStore.getState().fetchResources()
        useResourceStore.getState().fetchResources()
        break
      case "layer_update":
        useCopStore.getState().fetchLayers()
        break
      case "geofence_update":
        useCopStore.getState().fetchGeofences()
        break
      case "new_alert":
        useCopStore.getState().addNotification()
        break
      case "risk.updated":
        useRiskStore.getState().fetchHotzones()
        break
    }
  } catch {
    /* ignore */
  }
}

export const useWebSocketStore = create<WsState>((set, get) => ({
  connected: false,
  lastEvent: null,
  eventLog: [],
  reconnectAttempts: 0,

  connect: () => {
    const token = useAuthStore.getState().token
    if (!token) return

    const protocol = window.location.protocol === "https:" ? "wss:" : "ws:"
    const wsUrl = `${protocol}//${window.location.host}/c2/ws?token=${encodeURIComponent(token)}`

    try {
      ws = new WebSocket(wsUrl)

      ws.onopen = () => {
        set({ connected: true, reconnectAttempts: 0 })
        useCopStore.getState().setWsConnected(true)
      }

      ws.onmessage = handleWsMessage

      ws.onclose = () => {
        set({ connected: false })
        useCopStore.getState().setWsConnected(false)
        const attempts = get().reconnectAttempts
        const delay = Math.min(1000 * Math.pow(2, attempts), MAX_RECONNECT_DELAY)
        set({ reconnectAttempts: attempts + 1 })
        reconnectTimer = setTimeout(() => get().connect(), delay)
      }

      ws.onerror = () => {
        set({ connected: false })
        useCopStore.getState().setWsConnected(false)
      }
    } catch {
      set({ connected: false })
      useCopStore.getState().setWsConnected(false)
    }
  },

  disconnect: () => {
    if (reconnectTimer) clearTimeout(reconnectTimer)
    if (ws) {
      ws.close()
      ws = null
    }
    set({ connected: false })
    useCopStore.getState().setWsConnected(false)
  },
}))
