import { create } from "zustand"
import type {
  CopIncident, CopIncidentDetail, CopOperationalLayer, CopOwnUnit,
  CopCriticalAsset, CopDecisionRecommendation, CopGeofence,
  CopRouteImpact, CopKpiData, Severity,
} from "../types/cop"
import { c2Service } from "../services/c2.service"

interface CopFilters {
  severity: Severity | "all"
  status: string
  incidentType: string
  region: string
  timeRange: string
  search: string
}

interface CopState {
  incidents: CopIncident[]
  selectedIncident: CopIncidentDetail | null
  layers: CopOperationalLayer[]
  activeLayers: Set<string>
  resources: CopOwnUnit[]
  criticalAssets: CopCriticalAsset[]
  recommendations: CopDecisionRecommendation[]
  geofences: CopGeofence[]
  routeImpacts: CopRouteImpact[]
  kpis: CopKpiData | null
  timeline: { id: string; action: string; description?: string; created_at: string; operator?: string }[]
  filters: CopFilters
  isLoading: boolean
  error: string | null
  wsConnected: boolean
  notifications: number
  lastUpdated: string | null

  fetchKpis: () => Promise<void>
  fetchIncidents: () => Promise<void>
  fetchLayers: () => Promise<void>
  fetchResources: () => Promise<void>
  fetchCriticalAssets: () => Promise<void>
  createCriticalAsset: (data: Partial<CopCriticalAsset>) => Promise<void>
  updateCriticalAsset: (id: string, data: Partial<CopCriticalAsset>) => Promise<void>
  deleteCriticalAsset: (id: string) => Promise<void>
  fetchGeofences: () => Promise<void>
  updateGeofence: (id: string, data: Partial<CopGeofence>) => Promise<void>
  deleteGeofence: (id: string) => Promise<void>
  fetchRouteImpacts: () => Promise<void>
  fetchTimeline: () => Promise<void>
  fetchRecommendations: (incidentId: string) => Promise<void>
  dismissRecommendation: (recommendationId: string) => Promise<void>
  fetchIncidentDetail: (incidentId: string) => Promise<void>
  createIncident: (data: Partial<CopIncident>) => Promise<void>
  confirmIncident: (incidentId: string) => Promise<void>
  discardIncident: (incidentId: string) => Promise<void>
  closeIncident: (incidentId: string) => Promise<void>
  deleteIncident: (incidentId: string) => Promise<void>
  restoreIncident: (incidentId: string) => Promise<void>
  updateIncident: (incidentId: string, data: Partial<CopIncident>) => Promise<void>
  assignIncident: (incidentId: string, assignedTo: string) => Promise<void>
  setLayer: (layerId: string, active: boolean) => void
  setFilter: (key: string, value: string) => void
  setSelectedIncident: (incident: CopIncidentDetail | null) => void
  setWsConnected: (connected: boolean) => void
  addNotification: () => void
  clearError: () => void
  addLayer: (data: Partial<CopOperationalLayer>) => Promise<void>
  updateLayer: (id: string, data: Partial<CopOperationalLayer>) => Promise<void>
  removeLayer: (id: string) => Promise<void>
  fetchAll: () => Promise<void>
  reset: () => void
}

export const useCopStore = create<CopState>((set, get) => ({
  incidents: [],
  selectedIncident: null,
  layers: [],
  activeLayers: new Set<string>(),
  resources: [],
  criticalAssets: [],
  recommendations: [],
  geofences: [],
  routeImpacts: [],
  kpis: null,
  timeline: [],
  filters: {
    severity: "all",
    status: "",
    incidentType: "",
    region: "",
    timeRange: "",
    search: "",
  },
  isLoading: false,
  error: null,
  wsConnected: false,
  notifications: 0,
  lastUpdated: null,

  fetchKpis: async () => {
    try {
      const kpis = await c2Service.getKpis()
      set({ kpis, lastUpdated: new Date().toISOString() })
    } catch {
      /* ignore */
    }
  },

  fetchIncidents: async () => {
    set({ isLoading: true, error: null })
    try {
      const { filters } = get()
      const result = await c2Service.listIncidents({
        min_severity: filters.severity !== "all" ? filters.severity : undefined,
        status: filters.status || undefined,
        incident_type: filters.incidentType || undefined,
        region: filters.region || undefined,
        time_range: filters.timeRange || undefined,
        search: filters.search || undefined,
      })
      set({ incidents: result.incidents, isLoading: false, lastUpdated: new Date().toISOString() })
    } catch (e) {
      set({ error: (e as { detail?: string }).detail || (e as Error).message, isLoading: false })
    }
  },

  fetchLayers: async () => {
    try {
      const layers = await c2Service.getLayers()
      const activeLayers = new Set(layers.filter((l) => l.enabled_by_default).map((l) => l.id))
      set({ layers, activeLayers })
    } catch { /* ignore */ }
  },

  fetchResources: async () => {
    try {
      const resources = await c2Service.listResources()
      set({ resources })
    } catch { /* ignore */ }
  },

  fetchCriticalAssets: async () => {
    try {
      const criticalAssets = await c2Service.listCriticalAssets()
      set({ criticalAssets })
    } catch { /* ignore */ }
  },

  createCriticalAsset: async (data) => {
    try {
      const asset = await c2Service.createCriticalAsset(data)
      set((s) => ({ criticalAssets: [...s.criticalAssets, asset] }))
    } catch { /* ignore */ }
  },

  updateCriticalAsset: async (id, data) => {
    try {
      const updated = await c2Service.updateCriticalAsset(id, data)
      set((s) => ({ criticalAssets: s.criticalAssets.map((a) => (a.id === id ? updated : a)) }))
    } catch { /* ignore */ }
  },

  deleteCriticalAsset: async (id) => {
    try {
      await c2Service.deleteCriticalAsset(id)
      set((s) => ({ criticalAssets: s.criticalAssets.filter((a) => a.id !== id) }))
    } catch { /* ignore */ }
  },

  fetchGeofences: async () => {
    try {
      const geofences = await c2Service.listGeofences()
      set({ geofences })
    } catch { /* ignore */ }
  },

  updateGeofence: async (id, data) => {
    try {
      const updated = await c2Service.updateGeofence(id, data)
      set((s) => ({ geofences: s.geofences.map((g) => (g.id === id ? updated : g)) }))
    } catch { /* ignore */ }
  },

  deleteGeofence: async (id) => {
    try {
      await c2Service.deleteGeofence(id)
      set((s) => ({ geofences: s.geofences.filter((g) => g.id !== id) }))
    } catch { /* ignore */ }
  },

  fetchRouteImpacts: async () => {
    try {
      const routeImpacts = await c2Service.listRouteImpacts()
      set({ routeImpacts })
    } catch { /* ignore */ }
  },

  fetchTimeline: async () => {
    try {
      const timeline = await c2Service.getGlobalTimeline()
      set({ timeline: timeline as { id: string; action: string; description?: string; created_at: string; operator?: string }[] })
    } catch { /* ignore */ }
  },

  fetchRecommendations: async (incidentId: string) => {
    try {
      const recommendations = await c2Service.getRecommendations(incidentId)
      set({ recommendations })
    } catch { /* ignore */ }
  },

  dismissRecommendation: async (recommendationId: string) => {
    try {
      await c2Service.dismissRecommendation(recommendationId)
      const { selectedIncident } = get()
      if (selectedIncident) {
        const recommendations = await c2Service.getRecommendations(selectedIncident.id)
        set({ recommendations })
      }
    } catch { /* ignore */ }
  },

  fetchIncidentDetail: async (incidentId: string) => {
    try {
      const selectedIncident = await c2Service.getIncident(incidentId)
      set({ selectedIncident })
    } catch { /* ignore */ }
  },

  createIncident: async (data) => {
    try {
      await c2Service.createIncident(data)
      get().fetchIncidents()
      get().fetchKpis()
    } catch { /* ignore */ }
  },

  confirmIncident: async (incidentId: string) => {
    try {
      await c2Service.confirmIncident(incidentId)
      get().fetchIncidents()
      get().fetchIncidentDetail(incidentId)
    } catch { /* ignore */ }
  },

  discardIncident: async (incidentId: string) => {
    try {
      await c2Service.discardIncident(incidentId)
      get().fetchIncidents()
      set({ selectedIncident: null })
    } catch { /* ignore */ }
  },

  closeIncident: async (incidentId: string) => {
    try {
      await c2Service.closeIncident(incidentId)
      get().fetchIncidents()
      set({ selectedIncident: null })
    } catch { /* ignore */ }
  },

  updateIncident: async (incidentId, data) => {
    try {
      await c2Service.updateIncident(incidentId, data)
      get().fetchIncidents()
      get().fetchIncidentDetail(incidentId)
    } catch { /* ignore */ }
  },

  deleteIncident: async (incidentId) => {
    try {
      await c2Service.deleteIncident(incidentId)
      await get().fetchIncidents()
      set({ selectedIncident: null, error: null })
    } catch (e) {
      // Antes hacia catch { /* ignore */ } y el fallo era invisible: el
      // incidente no se borraba y no habia aviso de nada.
      set({ error: `No se pudo eliminar: ${(e as { detail?: string }).detail || (e as Error).message}` })
    }
  },

  restoreIncident: async (incidentId) => {
    try {
      await c2Service.restoreIncident(incidentId)
      await get().fetchIncidents()
      set({ error: null })
    } catch (e) {
      set({ error: `No se pudo restaurar: ${(e as { detail?: string }).detail || (e as Error).message}` })
    }
  },

  assignIncident: async (incidentId, assignedTo) => {
    try {
      await c2Service.assignIncident(incidentId, assignedTo)
      get().fetchIncidents()
      get().fetchIncidentDetail(incidentId)
    } catch { /* ignore */ }
  },

  setLayer: (layerId, active) => {
    const activeLayers = new Set(get().activeLayers)
    if (active) activeLayers.add(layerId)
    else activeLayers.delete(layerId)
    set({ activeLayers })
  },

  addLayer: async (data) => {
    try {
      const layer = await c2Service.createLayer(data)
      set((s) => ({ layers: [...s.layers, layer] }))
    } catch { /* ignore */ }
  },

  updateLayer: async (id, data) => {
    try {
      const updated = await c2Service.updateLayer(id, data)
      set((s) => ({ layers: s.layers.map((l) => (l.id === id ? updated : l)) }))
    } catch { /* ignore */ }
  },

  removeLayer: async (id) => {
    try {
      await c2Service.deleteLayer(id)
      set((s) => ({
        layers: s.layers.filter((l) => l.id !== id),
        activeLayers: new Set([...s.activeLayers].filter((l) => l !== id)),
      }))
    } catch { /* ignore */ }
  },

  setFilter: (key, value) => {
    set((state) => ({ filters: { ...state.filters, [key]: value } }))
  },

  setSelectedIncident: (incident) => {
    set({ selectedIncident: incident })
  },

  setWsConnected: (connected) => set({ wsConnected: connected }),

  addNotification: () => set((state) => ({ notifications: state.notifications + 1 })),

  clearError: () => set({ error: null }),

  fetchAll: async () => {
    const store = get()
    await Promise.all([
      store.fetchKpis(),
      store.fetchIncidents(),
      store.fetchLayers(),
      store.fetchResources(),
      store.fetchCriticalAssets(),
      store.fetchGeofences(),
      store.fetchRouteImpacts(),
      store.fetchTimeline(),
    ])
  },

  reset: () => {
    set({
      incidents: [],
      selectedIncident: null,
      layers: [],
      activeLayers: new Set<string>(),
      resources: [],
      criticalAssets: [],
      recommendations: [],
      geofences: [],
      routeImpacts: [],
      kpis: null,
      timeline: [],
      isLoading: false,
      error: null,
      wsConnected: false,
      notifications: 0,
      lastUpdated: null,
    })
  },
}))
