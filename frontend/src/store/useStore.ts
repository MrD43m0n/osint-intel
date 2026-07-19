import { create } from "zustand"
import type { IntelEvent, Alert as AlertType, KPIMetric, ActivityData, EventTypeData, SourceData, Entity } from "../types"
import { API_BASE, apiFetch } from "../utils/api"
import { useAuthStore } from "./useAuthStore"

interface LocationRegion {
  key: string
  name: string
  districts: string[]
}

const TYPE_MAP: Record<string, string> = {
  Todos: "all",
  Seguridad: "security",
  Social: "social_event",
  Desastres: "natural_disaster",
  Político: "organizational_event",
}

const RISK_MAP: Record<string, string> = {
  Todos: "all",
  Crítico: "critico",
  Alto: "alto",
  Moderado: "medio",
  Bajo: "bajo",
}

interface AppState {
  events: IntelEvent[]
  alerts: AlertType[]
  kpis: KPIMetric[]
  activityData: ActivityData[]
  eventTypeData: EventTypeData[]
  sourceData: SourceData[]
  entities: Entity[]
  locationData: LocationRegion[]
  selectedEvent: IntelEvent | null
  filterRegions: string[]
  filterDistricts: string[]
  filterType: string
  filterRisk: string
  filterTimeRange: string
  searchQuery: string
  notifications: number
  isLoading: boolean
  error: string | null

  fetchEvents: () => Promise<void>
  fetchAlerts: () => Promise<void>
  fetchKPIs: () => Promise<void>
  fetchActivityData: () => Promise<void>
  fetchEventTypeData: () => Promise<void>
  fetchSourceData: () => Promise<void>
  fetchEntities: () => Promise<void>
  fetchLocations: () => Promise<void>
  fetchAll: () => Promise<void>

  setSelectedEvent: (event: IntelEvent | null) => void
  toggleFilterRegion: (key: string) => void
  toggleFilterDistrict: (district: string) => void
  setFilterType: (type: string) => void
  setFilterRisk: (risk: string) => void
  setFilterTimeRange: (range: string) => void
  setSearchQuery: (query: string) => void
  incrementNotifications: () => void
}

let ws: WebSocket | null = null

function connectWebSocket(set: (fn: (state: AppState) => Partial<AppState>) => void) {
  const token = useAuthStore.getState().token
  if (!token) return
  const protocol = window.location.protocol === "https:" ? "wss:" : "ws:"
  const wsUrl = `${protocol}//${window.location.host}/ws?token=${encodeURIComponent(token)}`
  try {
    ws = new WebSocket(wsUrl)
    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data)
        if (data.type === "new_alert") {
          set((state) => ({
            notifications: state.notifications + 1,
          }))
        }
      } catch {
        // ignore parse errors
      }
    }
    ws.onclose = () => {
      setTimeout(() => connectWebSocket(set), 5000)
    }
  } catch {
    // ws not available
  }
}

export const useStore = create<AppState>((set, get) => ({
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

  fetchEvents: async () => {
    try {
      set({ isLoading: true, error: null })
      const { filterRegions, filterDistricts, filterType, filterRisk, filterTimeRange, searchQuery, locationData } = get()
      const params = new URLSearchParams()
      const apiType = TYPE_MAP[filterType] || filterType
      if (apiType && apiType !== "all") params.set("event_type", apiType)
      const apiRisk = RISK_MAP[filterRisk] || filterRisk
      if (apiRisk && apiRisk !== "all") params.set("risk_level", apiRisk)
      if (filterRegions.length > 0) {
        const names = filterRegions.map((key) => {
          const r = locationData.find((r) => r.key === key)
          return r ? r.name : key
        })
        params.set("regions", names.join(","))
      }
      if (filterDistricts.length > 0) params.set("districts", filterDistricts.join(","))
      if (filterTimeRange && filterTimeRange !== "all") params.set("time_range", filterTimeRange)
      if (searchQuery) params.set("search", searchQuery)
      const qs = params.toString()
      const response = await apiFetch(`${API_BASE}/events${qs ? `?${qs}` : ""}`)
      if (!response.ok) throw new Error("Failed to fetch events")
      const data = await response.json()
      set({ events: data.events || [], isLoading: false })
    } catch (error) {
      set({ error: (error as Error).message, isLoading: false })
    }
  },

  fetchAlerts: async () => {
    try {
      set({ isLoading: true, error: null })
      const response = await apiFetch(`${API_BASE}/alerts`)
      if (!response.ok) throw new Error("Failed to fetch alerts")
      const data = await response.json()
      set({
        alerts: data.alerts || [],
        notifications: data.alerts?.filter((a: AlertType) => a.status === "active").length || 0,
        isLoading: false,
      })
    } catch (error) {
      set({ error: (error as Error).message, isLoading: false })
    }
  },

  fetchKPIs: async () => {
    try {
      const response = await apiFetch(`${API_BASE}/kpis`)
      if (!response.ok) throw new Error("Failed to fetch KPIs")
      const data = await response.json()
      set({ kpis: data.kpis || [] })
    } catch (error) {
      console.error("Error fetching KPIs:", error)
    }
  },

  fetchActivityData: async () => {
    try {
      const response = await apiFetch(`${API_BASE}/activity`)
      if (!response.ok) throw new Error("Failed to fetch activity data")
      const data = await response.json()
      set({ activityData: data.activity || [] })
    } catch (error) {
      console.error("Error fetching activity data:", error)
    }
  },

  fetchEventTypeData: async () => {
    try {
      const response = await apiFetch(`${API_BASE}/event-types`)
      if (!response.ok) throw new Error("Failed to fetch event types")
      const data = await response.json()
      set({ eventTypeData: data.types || [] })
    } catch (error) {
      console.error("Error fetching event types:", error)
    }
  },

  fetchSourceData: async () => {
    try {
      const response = await apiFetch(`${API_BASE}/sources`)
      if (!response.ok) throw new Error("Failed to fetch sources")
      const data = await response.json()
      set({ sourceData: data.sources || [] })
    } catch (error) {
      console.error("Error fetching sources:", error)
    }
  },

  fetchEntities: async () => {
    try {
      const response = await apiFetch(`${API_BASE}/entities`)
      if (!response.ok) throw new Error("Failed to fetch entities")
      const data = await response.json()
      set({ entities: data.entities || [] })
    } catch (error) {
      console.error("Error fetching entities:", error)
    }
  },

  fetchLocations: async () => {
    try {
      const response = await apiFetch(`${API_BASE}/events/locations`)
      if (!response.ok) throw new Error("Failed to fetch locations")
      const data = await response.json()
      set({ locationData: data.regions || [] })
    } catch {
      // silent fail
    }
  },

  fetchAll: async () => {
    const store = get()
    await Promise.all([
      store.fetchEvents(),
      store.fetchAlerts(),
      store.fetchKPIs(),
      store.fetchActivityData(),
      store.fetchEventTypeData(),
      store.fetchSourceData(),
      store.fetchEntities(),
      store.fetchLocations(),
    ])
    connectWebSocket(set)
  },

  setSelectedEvent: (event) => set({ selectedEvent: event }),

  toggleFilterRegion: (key: string) => {
    const { filterRegions, filterDistricts, locationData } = get()
    const exists = filterRegions.includes(key)
    const region = locationData.find((r) => r.key === key)
    let newRegions: string[]
    let newDistricts = filterDistricts

    if (exists) {
      newRegions = filterRegions.filter((r) => r !== key)
      if (region) {
        newDistricts = filterDistricts.filter((d) => !region.districts.includes(d))
      }
    } else {
      newRegions = [...filterRegions, key]
    }

    set({ filterRegions: newRegions, filterDistricts: newDistricts })
    get().fetchEvents()
  },

  toggleFilterDistrict: (district: string) => {
    const { filterDistricts } = get()
    const exists = filterDistricts.includes(district)
    set({ filterDistricts: exists ? filterDistricts.filter((d) => d !== district) : [...filterDistricts, district] })
    get().fetchEvents()
  },

  setFilterType: (type) => {
    set({ filterType: type })
    get().fetchEvents()
  },

  setFilterRisk: (risk) => {
    set({ filterRisk: risk })
    get().fetchEvents()
  },

  setFilterTimeRange: (range) => {
    set({ filterTimeRange: range })
    get().fetchEvents()
  },

  setSearchQuery: (query) => {
    set({ searchQuery: query })
  },

  incrementNotifications: () =>
    set((state) => ({ notifications: state.notifications + 1 })),
}))
