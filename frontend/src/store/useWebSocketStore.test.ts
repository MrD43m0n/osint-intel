import { afterEach, beforeEach, describe, expect, it, vi } from "vitest"
import { useWebSocketStore } from "./useWebSocketStore"
import { useAuthStore } from "./useAuthStore"
import { useCopStore } from "./useCopStore"
import { useResourceStore } from "./useResourceStore"
import { useRiskStore } from "./useRiskStore"

// Contrato con el backend (PR-77): cada evento que emite el servidor debe refrescar su pantalla.
class FakeSocket {
  static last: FakeSocket | null = null
  onopen: (() => void) | null = null
  onmessage: ((event: { data: string }) => void) | null = null
  onclose: (() => void) | null = null
  onerror: (() => void) | null = null
  constructor(public url: string) {
    FakeSocket.last = this
  }
  close() {}
}

function emit(message: Record<string, unknown>) {
  FakeSocket.last?.onmessage?.({ data: JSON.stringify(message) })
}

describe("useWebSocketStore: contrato con los eventos del backend", () => {
  beforeEach(() => {
    vi.stubGlobal("WebSocket", FakeSocket)
    useAuthStore.setState({ token: "token-de-prueba" })
    useCopStore.setState({
      fetchIncidents: vi.fn(),
      fetchKpis: vi.fn(),
      fetchResources: vi.fn(),
      fetchLayers: vi.fn(),
      fetchGeofences: vi.fn(),
      addNotification: vi.fn(),
    })
    useResourceStore.setState({ fetchResources: vi.fn() })
    useRiskStore.setState({ fetchHotzones: vi.fn() })
    useWebSocketStore.setState({ lastEvent: null, eventLog: [] })
    useWebSocketStore.getState().connect()
  })

  afterEach(() => {
    useWebSocketStore.getState().disconnect()
    vi.unstubAllGlobals()
  })

  it.each(["new_incident", "incident_updated", "incident_deleted"])(
    "%s refresca incidentes y KPI",
    (type) => {
      emit({ type, data: { id: "1" } })
      expect(useCopStore.getState().fetchIncidents).toHaveBeenCalled()
      expect(useCopStore.getState().fetchKpis).toHaveBeenCalled()
    },
  )

  it.each(["resource_updated", "resource.status_changed"])(
    "%s refresca recursos en ambos stores",
    (type) => {
      emit({ type, data: { id: "u1" } })
      expect(useCopStore.getState().fetchResources).toHaveBeenCalled()
      expect(useResourceStore.getState().fetchResources).toHaveBeenCalled()
    },
  )

  it("layer_update refresca capas y geofence_update refresca geocercas", () => {
    emit({ type: "layer_update", data: { id: "l1", action: "created" } })
    emit({ type: "geofence_update", data: { id: "g1", action: "updated" } })
    expect(useCopStore.getState().fetchLayers).toHaveBeenCalled()
    expect(useCopStore.getState().fetchGeofences).toHaveBeenCalled()
  })

  it("new_alert, con los campos en la raíz del mensaje, suma una notificación", () => {
    emit({ type: "new_alert", event_id: 7, severity: "critico", title: "Sismo", message: "x", score: 0.9 })
    expect(useCopStore.getState().addNotification).toHaveBeenCalledTimes(1)
  })

  it("ping no se registra como evento", () => {
    emit({ type: "ping" })
    expect(useWebSocketStore.getState().lastEvent).toBeNull()
  })
})
