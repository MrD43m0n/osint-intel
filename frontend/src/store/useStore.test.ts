import { describe, it, expect, beforeEach, vi } from "vitest"
import { useStore } from "./useStore"
import { apiFetch } from "../utils/api"
import type { IntelEvent, Alert as AlertType } from "../types"

vi.mock("../utils/api", () => ({
  API_BASE: "/api",
  apiFetch: vi.fn(),
}))

// useStore.fetchAll() abre un WebSocket si hay token en useAuthStore; se mockea
// sin token para que ese branch quede inactivo y no deje un socket real abierto.
vi.mock("./useAuthStore", () => ({
  useAuthStore: { getState: () => ({ token: null }) },
}))

const initialState = {
  events: [],
  alerts: [],
  kpis: [],
  activityData: [],
  eventTypeData: [],
  sourceData: [],
  entities: [],
  locationData: [],
  selectedEvent: null,
  filterRegions: [],
  filterDistricts: [],
  filterType: "Todos",
  filterRisk: "Todos",
  filterTimeRange: "all",
  searchQuery: "",
  notifications: 0,
  isLoading: false,
  error: null,
}

function okResponse(body: unknown) {
  return { ok: true, json: async () => body } as unknown as Response
}

function notOkResponse() {
  return { ok: false, json: async () => ({}) } as unknown as Response
}

const mockEvent: IntelEvent = {
  id: 1,
  title: "Bloqueo en Panamericana",
  type: "security",
  summary: "Bloqueo vial reportado",
  location: "Lima",
  lat: -12.05,
  lng: -77.03,
  risk_score: 70,
  risk_level: "alto",
  mentions_count: 5,
  source_diversity: 2,
  spike_score: 0.5,
  is_spike: false,
  created_at: "2026-12-01T00:00:00Z",
  last_updated_at: "2026-12-01T00:00:00Z",
  entities: null,
}

const mockAlert: AlertType = {
  id: "a-1",
  event_id: 1,
  title: "Alerta de bloqueo",
  message: "Bloqueo vial",
  location: "Lima",
  severity: "alto",
  risk_score: 70,
  status: "active",
  created_at: "2026-12-01T00:00:00Z",
  is_spike: false,
}

describe("useStore", () => {
  beforeEach(() => {
    useStore.setState(initialState)
    vi.clearAllMocks()
  })

  describe("fetchEvents", () => {
    it("exitoso actualiza events y apaga isLoading", async () => {
      vi.mocked(apiFetch).mockResolvedValue(okResponse({ events: [mockEvent] }))

      await useStore.getState().fetchEvents()

      const state = useStore.getState()
      expect(state.events).toEqual([mockEvent])
      expect(state.isLoading).toBe(false)
      expect(state.error).toBeNull()
      expect(apiFetch).toHaveBeenCalledWith("/api/events")
    })

    it("arma los query params a partir de los filtros activos del store", async () => {
      vi.mocked(apiFetch).mockResolvedValue(okResponse({ events: [] }))
      useStore.setState({
        locationData: [{ key: "lima", name: "Lima Metropolitana", districts: ["Miraflores"] }],
        filterRegions: ["lima"],
        filterDistricts: ["Miraflores"],
        filterType: "Seguridad",
        filterRisk: "Crítico",
        filterTimeRange: "24h",
        searchQuery: "bloqueo",
      })

      await useStore.getState().fetchEvents()

      const url = vi.mocked(apiFetch).mock.calls[0][0] as string
      expect(url).toContain("event_type=security")
      expect(url).toContain("risk_level=critico")
      expect(url).toContain("regions=Lima+Metropolitana")
      expect(url).toContain("districts=Miraflores")
      expect(url).toContain("time_range=24h")
      expect(url).toContain("search=bloqueo")
    })

    it("con región sin coincidencia en locationData usa el key tal cual", async () => {
      vi.mocked(apiFetch).mockResolvedValue(okResponse({ events: [] }))
      useStore.setState({ filterRegions: ["region-desconocida"] })

      await useStore.getState().fetchEvents()

      const url = vi.mocked(apiFetch).mock.calls[0][0] as string
      expect(url).toContain("regions=region-desconocida")
    })

    it("con respuesta no-ok setea error y apaga isLoading", async () => {
      vi.mocked(apiFetch).mockResolvedValue(notOkResponse())

      await useStore.getState().fetchEvents()

      const state = useStore.getState()
      expect(state.error).toBe("Failed to fetch events")
      expect(state.isLoading).toBe(false)
    })

    it("con error de red setea error sin lanzar excepción", async () => {
      vi.mocked(apiFetch).mockRejectedValue(new Error("network error"))

      await expect(useStore.getState().fetchEvents()).resolves.toBeUndefined()
      expect(useStore.getState().error).toBe("network error")
      expect(useStore.getState().isLoading).toBe(false)
    })
  })

  describe("fetchAlerts", () => {
    it("exitoso actualiza alerts y cuenta las notificaciones activas", async () => {
      vi.mocked(apiFetch).mockResolvedValue(okResponse({ alerts: [mockAlert, { ...mockAlert, id: "a-2", status: "closed" }] }))

      await useStore.getState().fetchAlerts()

      const state = useStore.getState()
      expect(state.alerts).toHaveLength(2)
      expect(state.notifications).toBe(1)
      expect(state.isLoading).toBe(false)
    })

    it("con respuesta no-ok setea error y apaga isLoading", async () => {
      vi.mocked(apiFetch).mockResolvedValue(notOkResponse())

      await useStore.getState().fetchAlerts()

      const state = useStore.getState()
      expect(state.error).toBe("Failed to fetch alerts")
      expect(state.isLoading).toBe(false)
    })

    it("con error de red setea error sin lanzar excepción", async () => {
      vi.mocked(apiFetch).mockRejectedValue(new Error("network error"))

      await expect(useStore.getState().fetchAlerts()).resolves.toBeUndefined()
      expect(useStore.getState().error).toBe("network error")
    })
  })

  describe("fetchKPIs", () => {
    it("exitoso actualiza kpis", async () => {
      const kpis = [{ label: "Eventos activos", value: 5, change: 1, trend: "up" as const, color: "red" }]
      vi.mocked(apiFetch).mockResolvedValue(okResponse({ kpis }))

      await useStore.getState().fetchKPIs()

      expect(useStore.getState().kpis).toEqual(kpis)
    })

    it("con respuesta no-ok no lanza excepción y deja kpis sin cambios", async () => {
      vi.mocked(apiFetch).mockResolvedValue(notOkResponse())

      await expect(useStore.getState().fetchKPIs()).resolves.toBeUndefined()
      expect(useStore.getState().kpis).toEqual([])
    })

    it("con error de red no lanza excepción", async () => {
      vi.mocked(apiFetch).mockRejectedValue(new Error("network error"))

      await expect(useStore.getState().fetchKPIs()).resolves.toBeUndefined()
      expect(useStore.getState().kpis).toEqual([])
    })
  })

  describe("fetchActivityData", () => {
    it("exitoso actualiza activityData", async () => {
      const activity = [{ hour: "08:00", events: 3, alerts: 1 }]
      vi.mocked(apiFetch).mockResolvedValue(okResponse({ activity }))

      await useStore.getState().fetchActivityData()

      expect(useStore.getState().activityData).toEqual(activity)
    })

    it("con error de red no lanza excepción", async () => {
      vi.mocked(apiFetch).mockRejectedValue(new Error("network error"))

      await expect(useStore.getState().fetchActivityData()).resolves.toBeUndefined()
      expect(useStore.getState().activityData).toEqual([])
    })
  })

  describe("fetchEventTypeData", () => {
    it("exitoso actualiza eventTypeData", async () => {
      const types = [{ name: "Seguridad", value: 10, color: "red" }]
      vi.mocked(apiFetch).mockResolvedValue(okResponse({ types }))

      await useStore.getState().fetchEventTypeData()

      expect(useStore.getState().eventTypeData).toEqual(types)
    })

    it("con error de red no lanza excepción", async () => {
      vi.mocked(apiFetch).mockRejectedValue(new Error("network error"))

      await expect(useStore.getState().fetchEventTypeData()).resolves.toBeUndefined()
      expect(useStore.getState().eventTypeData).toEqual([])
    })
  })

  describe("fetchSourceData", () => {
    it("exitoso actualiza sourceData", async () => {
      const sources = [{ name: "Twitter", count: 20, trend: 1, icon: "twitter" }]
      vi.mocked(apiFetch).mockResolvedValue(okResponse({ sources }))

      await useStore.getState().fetchSourceData()

      expect(useStore.getState().sourceData).toEqual(sources)
    })

    it("con error de red no lanza excepción", async () => {
      vi.mocked(apiFetch).mockRejectedValue(new Error("network error"))

      await expect(useStore.getState().fetchSourceData()).resolves.toBeUndefined()
      expect(useStore.getState().sourceData).toEqual([])
    })
  })

  describe("fetchEntities", () => {
    it("exitoso actualiza entities", async () => {
      const entities = [{ name: "Juan Pérez", type: "PERSON", mentions: 3, risk_score: 20 }]
      vi.mocked(apiFetch).mockResolvedValue(okResponse({ entities }))

      await useStore.getState().fetchEntities()

      expect(useStore.getState().entities).toEqual(entities)
    })

    it("con error de red no lanza excepción", async () => {
      vi.mocked(apiFetch).mockRejectedValue(new Error("network error"))

      await expect(useStore.getState().fetchEntities()).resolves.toBeUndefined()
      expect(useStore.getState().entities).toEqual([])
    })
  })

  describe("fetchLocations", () => {
    it("exitoso actualiza locationData", async () => {
      const regions = [{ key: "lima", name: "Lima Metropolitana", districts: ["Miraflores"] }]
      vi.mocked(apiFetch).mockResolvedValue(okResponse({ regions }))

      await useStore.getState().fetchLocations()

      expect(useStore.getState().locationData).toEqual(regions)
    })

    it("con error de red no lanza excepción y deja locationData sin cambios", async () => {
      vi.mocked(apiFetch).mockRejectedValue(new Error("network error"))

      await expect(useStore.getState().fetchLocations()).resolves.toBeUndefined()
      expect(useStore.getState().locationData).toEqual([])
    })
  })

  describe("fetchAll", () => {
    it("dispara todas las cargas iniciales", async () => {
      vi.mocked(apiFetch).mockImplementation(async (url: string) => {
        if (url.includes("/events/locations")) return okResponse({ regions: [] })
        if (url.includes("/events")) return okResponse({ events: [] })
        if (url.includes("/alerts")) return okResponse({ alerts: [] })
        if (url.includes("/kpis")) return okResponse({ kpis: [] })
        if (url.includes("/activity")) return okResponse({ activity: [] })
        if (url.includes("/event-types")) return okResponse({ types: [] })
        if (url.includes("/sources")) return okResponse({ sources: [] })
        if (url.includes("/entities")) return okResponse({ entities: [] })
        return okResponse({})
      })

      await useStore.getState().fetchAll()

      const calledUrls = vi.mocked(apiFetch).mock.calls.map((c) => c[0])
      expect(calledUrls.some((u) => String(u).includes("/events/locations"))).toBe(true)
      expect(calledUrls.some((u) => String(u).includes("/alerts"))).toBe(true)
      expect(calledUrls.some((u) => String(u).includes("/kpis"))).toBe(true)
      expect(calledUrls.some((u) => String(u).includes("/activity"))).toBe(true)
      expect(calledUrls.some((u) => String(u).includes("/event-types"))).toBe(true)
      expect(calledUrls.some((u) => String(u).includes("/sources"))).toBe(true)
      expect(calledUrls.some((u) => String(u).includes("/entities"))).toBe(true)
    })
  })

  describe("acciones síncronas", () => {
    it("setSelectedEvent actualiza y limpia selectedEvent", () => {
      useStore.getState().setSelectedEvent(mockEvent)
      expect(useStore.getState().selectedEvent).toEqual(mockEvent)

      useStore.getState().setSelectedEvent(null)
      expect(useStore.getState().selectedEvent).toBeNull()
    })

    it("toggleFilterRegion agrega una región nueva y dispara fetchEvents", async () => {
      vi.mocked(apiFetch).mockResolvedValue(okResponse({ events: [] }))

      useStore.getState().toggleFilterRegion("lima")
      await new Promise((resolve) => setTimeout(resolve, 0))

      expect(useStore.getState().filterRegions).toEqual(["lima"])
      expect(apiFetch).toHaveBeenCalled()
    })

    it("toggleFilterRegion quita una región existente y sus distritos asociados", async () => {
      vi.mocked(apiFetch).mockResolvedValue(okResponse({ events: [] }))
      useStore.setState({
        locationData: [{ key: "lima", name: "Lima Metropolitana", districts: ["Miraflores", "Surco"] }],
        filterRegions: ["lima"],
        filterDistricts: ["Miraflores", "Otro"],
      })

      useStore.getState().toggleFilterRegion("lima")
      await new Promise((resolve) => setTimeout(resolve, 0))

      const state = useStore.getState()
      expect(state.filterRegions).toEqual([])
      expect(state.filterDistricts).toEqual(["Otro"])
    })

    it("toggleFilterDistrict agrega y luego quita un distrito", async () => {
      vi.mocked(apiFetch).mockResolvedValue(okResponse({ events: [] }))

      useStore.getState().toggleFilterDistrict("Miraflores")
      await new Promise((resolve) => setTimeout(resolve, 0))
      expect(useStore.getState().filterDistricts).toEqual(["Miraflores"])

      useStore.getState().toggleFilterDistrict("Miraflores")
      await new Promise((resolve) => setTimeout(resolve, 0))
      expect(useStore.getState().filterDistricts).toEqual([])
    })

    it("setFilterType actualiza filterType y dispara fetchEvents", async () => {
      vi.mocked(apiFetch).mockResolvedValue(okResponse({ events: [] }))

      useStore.getState().setFilterType("Social")
      await new Promise((resolve) => setTimeout(resolve, 0))

      expect(useStore.getState().filterType).toBe("Social")
      expect(apiFetch).toHaveBeenCalled()
    })

    it("setFilterRisk actualiza filterRisk y dispara fetchEvents", async () => {
      vi.mocked(apiFetch).mockResolvedValue(okResponse({ events: [] }))

      useStore.getState().setFilterRisk("Alto")
      await new Promise((resolve) => setTimeout(resolve, 0))

      expect(useStore.getState().filterRisk).toBe("Alto")
      expect(apiFetch).toHaveBeenCalled()
    })

    it("setFilterTimeRange actualiza filterTimeRange y dispara fetchEvents", async () => {
      vi.mocked(apiFetch).mockResolvedValue(okResponse({ events: [] }))

      useStore.getState().setFilterTimeRange("7d")
      await new Promise((resolve) => setTimeout(resolve, 0))

      expect(useStore.getState().filterTimeRange).toBe("7d")
      expect(apiFetch).toHaveBeenCalled()
    })

    it("setSearchQuery actualiza searchQuery sin disparar fetchEvents", () => {
      useStore.getState().setSearchQuery("bloqueo")

      expect(useStore.getState().searchQuery).toBe("bloqueo")
      expect(apiFetch).not.toHaveBeenCalled()
    })

    it("incrementNotifications incrementa el contador", () => {
      expect(useStore.getState().notifications).toBe(0)

      useStore.getState().incrementNotifications()
      useStore.getState().incrementNotifications()

      expect(useStore.getState().notifications).toBe(2)
    })
  })
})
