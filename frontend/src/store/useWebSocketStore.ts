import { create } from "zustand"
import { useAuthStore } from "./useAuthStore"
import { useCopStore } from "./useCopStore"
import { useRiskStore } from "./useRiskStore"
import { useResourceStore } from "./useResourceStore"

type WsEventType =
  | "ping"
  | "incident.created"
  | "incident.updated"
  | "incident.severity_changed"
  | "incident.confirmed"
  | "incident.closed"
  | "risk.updated"
  | "correlation.created"
  | "source.added"
  | "recommendation.created"
  | "resource.status_changed"
  | "task.assigned"
  | "critical_alert.created"

interface WsEvent {
  type: WsEventType
  data: Record<string, unknown>
  timestamp?: string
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
      case "incident.created":
      case "incident.updated":
      case "incident.confirmed":
      case "incident.severity_changed":
        useCopStore.getState().fetchIncidents()
        useCopStore.getState().fetchKpis()
        break
      case "incident.closed":
        useCopStore.getState().fetchIncidents()
        useCopStore.getState().fetchKpis()
        break
      case "risk.updated":
        useRiskStore.getState().fetchHotzones()
        break
      case "resource.status_changed":
        useCopStore.getState().fetchResources()
        useResourceStore.getState().fetchResources()
        break
      case "critical_alert.created":
        useCopStore.getState().addNotification()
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
