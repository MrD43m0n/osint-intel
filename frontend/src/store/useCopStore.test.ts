import { describe, it, expect, beforeEach, vi } from "vitest"
import { useCopStore } from "./useCopStore"
import { c2Service } from "../services/c2.service"
import type {
  CopIncident, CopKpiData, CopCriticalAsset, CopOperationalLayer,
  CopOwnUnit, CopGeofence, CopRouteImpact, CopDecisionRecommendation,
  CopIncidentDetail,
} from "../types/cop"

vi.mock("../services/c2.service", () => ({
  c2Service: {
    getKpis: vi.fn(),
    listIncidents: vi.fn(),
    getLayers: vi.fn(),
    listResources: vi.fn(),
    listCriticalAssets: vi.fn(),
    createCriticalAsset: vi.fn(),
    updateCriticalAsset: vi.fn(),
    deleteCriticalAsset: vi.fn(),
    listGeofences: vi.fn(),
    updateGeofence: vi.fn(),
    deleteGeofence: vi.fn(),
    listRouteImpacts: vi.fn(),
    getGlobalTimeline: vi.fn(),
    getRecommendations: vi.fn(),
    dismissRecommendation: vi.fn(),
    getIncident: vi.fn(),
    createIncident: vi.fn(),
    confirmIncident: vi.fn(),
    discardIncident: vi.fn(),
    closeIncident: vi.fn(),
    updateIncident: vi.fn(),
    deleteIncident: vi.fn(),
    assignIncident: vi.fn(),
    createLayer: vi.fn(),
    updateLayer: vi.fn(),
    deleteLayer: vi.fn(),
  },
}))

const mockIncident: CopIncident = {
  id: "inc-1",
  incident_type: "bloqueo_vial",
  title: "Bloqueo en carretera",
  status: "nuevo",
  severity: "alto",
  confidence: 0.8,
  source_system: "sutran",
  risk_score: 60,
  related_incident_ids: [],
  evidence_urls: [],
  tags: [],
  created_at: "2026-12-01T00:00:00Z",
  updated_at: "2026-12-01T00:00:00Z",
}

const mockIncidentDetail: CopIncidentDetail = {
  ...mockIncident,
  updates: [],
  sources: [],
  evidence: [],
}

const mockLayerEnabled: CopOperationalLayer = {
  id: "layer-1",
  name: "Capa Seguridad",
  category: "security",
  enabled_by_default: true,
  order: 1,
  render_type: "marker",
}

const mockLayerDisabled: CopOperationalLayer = {
  id: "layer-2",
  name: "Capa Transporte",
  category: "transporte",
  enabled_by_default: false,
  order: 2,
  render_type: "marker",
}

const mockResource: CopOwnUnit = {
  id: "res-1",
  unit_type: "patrulla",
  name: "Patrulla 1",
  status: "disponible",
  equipment: [],
}

const mockGeofence: CopGeofence = {
  id: "geo-1",
  name: "Zona Centro",
  geofence_type: "circular",
  geometry: "{}",
  is_active: true,
  alert_on_entry: true,
  alert_on_exit: false,
}

const mockRouteImpact: CopRouteImpact = {
  id: "route-1",
  incident_id: "inc-1",
  route_name: "Panamericana",
  route_type: "nacional",
  impact_level: "alto",
}

const mockRecommendation: CopDecisionRecommendation = {
  id: "rec-1",
  incident_id: "inc-1",
  trigger_type: "alta_severidad",
  title: "Desplegar unidad cercana",
  priority: "alta",
  is_applied: false,
  created_at: "2026-12-01T00:00:00Z",
}

describe("useCopStore", () => {
  beforeEach(() => {
    useCopStore.getState().reset()
    vi.clearAllMocks()
  })

  it("fetchKpis exitoso actualiza kpis y lastUpdated", async () => {
    const kpis: CopKpiData = {
      active_incidents: 3,
      critical_alerts: 1,
      new_events_last_hour: 2,
      affected_routes: 0,
      available_resources: 5,
      confirmed_incidents: 1,
      evaluating_incidents: 2,
      active_hotspots: 1,
    }
    vi.mocked(c2Service.getKpis).mockResolvedValue(kpis)

    await useCopStore.getState().fetchKpis()

    const state = useCopStore.getState()
    expect(state.kpis).toEqual(kpis)
    expect(state.lastUpdated).not.toBeNull()
  })

  it("fetchKpis con error de red no lanza excepción y deja kpis sin cambios", async () => {
    vi.mocked(c2Service.getKpis).mockRejectedValue(new Error("network error"))

    await expect(useCopStore.getState().fetchKpis()).resolves.toBeUndefined()
    expect(useCopStore.getState().kpis).toBeNull()
  })

  it("fetchIncidents exitoso actualiza incidents y apaga isLoading", async () => {
    vi.mocked(c2Service.listIncidents).mockResolvedValue({
      incidents: [mockIncident],
      total: 1,
      page: 1,
      page_size: 20,
    })

    await useCopStore.getState().fetchIncidents()

    const state = useCopStore.getState()
    expect(state.incidents).toEqual([mockIncident])
    expect(state.isLoading).toBe(false)
    expect(state.error).toBeNull()
  })

  it("fetchIncidents con error de red setea error sin excepción no controlada y apaga isLoading", async () => {
    vi.mocked(c2Service.listIncidents).mockRejectedValue(new Error("network error"))

    await expect(useCopStore.getState().fetchIncidents()).resolves.toBeUndefined()

    const state = useCopStore.getState()
    expect(state.error).toBe("network error")
    expect(state.isLoading).toBe(false)
  })

  it("fetchIncidents envía los filtros activos del store al servicio", async () => {
    vi.mocked(c2Service.listIncidents).mockResolvedValue({
      incidents: [],
      total: 0,
      page: 1,
      page_size: 20,
    })
    useCopStore.getState().setFilter("region", "Lima")
    useCopStore.getState().setFilter("severity", "alto")

    await useCopStore.getState().fetchIncidents()

    expect(c2Service.listIncidents).toHaveBeenCalledWith(
      expect.objectContaining({ region: "Lima", min_severity: "alto" })
    )
  })

  it("createCriticalAsset exitoso agrega el activo creado a la lista", async () => {
    const created: CopCriticalAsset = {
      id: "asset-1",
      asset_type: "hospital",
      name: "Hospital Central",
      lat: -12.05,
      lng: -77.03,
      status: "operativo",
      tags: [],
    }
    vi.mocked(c2Service.createCriticalAsset).mockResolvedValue(created)

    await useCopStore.getState().createCriticalAsset({ name: "Hospital Central" })

    expect(useCopStore.getState().criticalAssets).toEqual([created])
  })

  it("createCriticalAsset con error de red no lanza excepción y no modifica la lista", async () => {
    vi.mocked(c2Service.createCriticalAsset).mockRejectedValue(new Error("network error"))

    await expect(
      useCopStore.getState().createCriticalAsset({ name: "Hospital Central" })
    ).resolves.toBeUndefined()
    expect(useCopStore.getState().criticalAssets).toEqual([])
  })

  it("updateCriticalAsset exitoso reemplaza el activo correspondiente en la lista", async () => {
    const asset: CopCriticalAsset = {
      id: "asset-1", asset_type: "hospital", name: "Hospital Central",
      lat: -12.05, lng: -77.03, status: "operativo", tags: [],
    }
    useCopStore.setState({ criticalAssets: [asset] })
    const updated = { ...asset, name: "Hospital Central Renovado" }
    vi.mocked(c2Service.updateCriticalAsset).mockResolvedValue(updated)

    await useCopStore.getState().updateCriticalAsset("asset-1", { name: "Hospital Central Renovado" })

    expect(useCopStore.getState().criticalAssets).toEqual([updated])
  })

  it("updateCriticalAsset con error de red no lanza excepción y no modifica la lista", async () => {
    const asset: CopCriticalAsset = {
      id: "asset-1", asset_type: "hospital", name: "Hospital Central",
      lat: -12.05, lng: -77.03, status: "operativo", tags: [],
    }
    useCopStore.setState({ criticalAssets: [asset] })
    vi.mocked(c2Service.updateCriticalAsset).mockRejectedValue(new Error("network error"))

    await expect(
      useCopStore.getState().updateCriticalAsset("asset-1", { name: "x" })
    ).resolves.toBeUndefined()
    expect(useCopStore.getState().criticalAssets).toEqual([asset])
  })

  it("deleteCriticalAsset exitoso elimina el activo de la lista", async () => {
    const asset: CopCriticalAsset = {
      id: "asset-1", asset_type: "hospital", name: "Hospital Central",
      lat: -12.05, lng: -77.03, status: "operativo", tags: [],
    }
    useCopStore.setState({ criticalAssets: [asset] })
    vi.mocked(c2Service.deleteCriticalAsset).mockResolvedValue(undefined)

    await useCopStore.getState().deleteCriticalAsset("asset-1")

    expect(useCopStore.getState().criticalAssets).toEqual([])
  })

  it("deleteCriticalAsset con error de red no lanza excepción y no modifica la lista", async () => {
    const asset: CopCriticalAsset = {
      id: "asset-1", asset_type: "hospital", name: "Hospital Central",
      lat: -12.05, lng: -77.03, status: "operativo", tags: [],
    }
    useCopStore.setState({ criticalAssets: [asset] })
    vi.mocked(c2Service.deleteCriticalAsset).mockRejectedValue(new Error("network error"))

    await expect(useCopStore.getState().deleteCriticalAsset("asset-1")).resolves.toBeUndefined()
    expect(useCopStore.getState().criticalAssets).toEqual([asset])
  })

  it("fetchLayers exitoso actualiza layers y activeLayers solo con los enabled_by_default", async () => {
    vi.mocked(c2Service.getLayers).mockResolvedValue([mockLayerEnabled, mockLayerDisabled])

    await useCopStore.getState().fetchLayers()

    const state = useCopStore.getState()
    expect(state.layers).toEqual([mockLayerEnabled, mockLayerDisabled])
    expect(state.activeLayers).toEqual(new Set(["layer-1"]))
  })

  it("fetchLayers con error de red no lanza excepción y deja layers sin cambios", async () => {
    vi.mocked(c2Service.getLayers).mockRejectedValue(new Error("network error"))

    await expect(useCopStore.getState().fetchLayers()).resolves.toBeUndefined()
    expect(useCopStore.getState().layers).toEqual([])
  })

  it("fetchResources exitoso actualiza resources", async () => {
    vi.mocked(c2Service.listResources).mockResolvedValue([mockResource])

    await useCopStore.getState().fetchResources()

    expect(useCopStore.getState().resources).toEqual([mockResource])
  })

  it("fetchResources con error de red no lanza excepción y deja resources sin cambios", async () => {
    vi.mocked(c2Service.listResources).mockRejectedValue(new Error("network error"))

    await expect(useCopStore.getState().fetchResources()).resolves.toBeUndefined()
    expect(useCopStore.getState().resources).toEqual([])
  })

  it("fetchCriticalAssets exitoso actualiza criticalAssets", async () => {
    const asset: CopCriticalAsset = {
      id: "asset-1", asset_type: "hospital", name: "Hospital Central",
      lat: -12.05, lng: -77.03, status: "operativo", tags: [],
    }
    vi.mocked(c2Service.listCriticalAssets).mockResolvedValue([asset])

    await useCopStore.getState().fetchCriticalAssets()

    expect(useCopStore.getState().criticalAssets).toEqual([asset])
  })

  it("fetchCriticalAssets con error de red no lanza excepción y deja criticalAssets sin cambios", async () => {
    vi.mocked(c2Service.listCriticalAssets).mockRejectedValue(new Error("network error"))

    await expect(useCopStore.getState().fetchCriticalAssets()).resolves.toBeUndefined()
    expect(useCopStore.getState().criticalAssets).toEqual([])
  })

  it("fetchGeofences exitoso actualiza geofences", async () => {
    vi.mocked(c2Service.listGeofences).mockResolvedValue([mockGeofence])

    await useCopStore.getState().fetchGeofences()

    expect(useCopStore.getState().geofences).toEqual([mockGeofence])
  })

  it("fetchGeofences con error de red no lanza excepción y deja geofences sin cambios", async () => {
    vi.mocked(c2Service.listGeofences).mockRejectedValue(new Error("network error"))

    await expect(useCopStore.getState().fetchGeofences()).resolves.toBeUndefined()
    expect(useCopStore.getState().geofences).toEqual([])
  })

  it("updateGeofence exitoso reemplaza la geofence correspondiente", async () => {
    useCopStore.setState({ geofences: [mockGeofence] })
    const updated = { ...mockGeofence, name: "Zona Centro Ampliada" }
    vi.mocked(c2Service.updateGeofence).mockResolvedValue(updated)

    await useCopStore.getState().updateGeofence("geo-1", { name: "Zona Centro Ampliada" })

    expect(useCopStore.getState().geofences).toEqual([updated])
  })

  it("updateGeofence con error de red no lanza excepción y no modifica la lista", async () => {
    useCopStore.setState({ geofences: [mockGeofence] })
    vi.mocked(c2Service.updateGeofence).mockRejectedValue(new Error("network error"))

    await expect(
      useCopStore.getState().updateGeofence("geo-1", { name: "x" })
    ).resolves.toBeUndefined()
    expect(useCopStore.getState().geofences).toEqual([mockGeofence])
  })

  it("deleteGeofence exitoso elimina la geofence de la lista", async () => {
    useCopStore.setState({ geofences: [mockGeofence] })
    vi.mocked(c2Service.deleteGeofence).mockResolvedValue(undefined)

    await useCopStore.getState().deleteGeofence("geo-1")

    expect(useCopStore.getState().geofences).toEqual([])
  })

  it("deleteGeofence con error de red no lanza excepción y no modifica la lista", async () => {
    useCopStore.setState({ geofences: [mockGeofence] })
    vi.mocked(c2Service.deleteGeofence).mockRejectedValue(new Error("network error"))

    await expect(useCopStore.getState().deleteGeofence("geo-1")).resolves.toBeUndefined()
    expect(useCopStore.getState().geofences).toEqual([mockGeofence])
  })

  it("fetchRouteImpacts exitoso actualiza routeImpacts", async () => {
    vi.mocked(c2Service.listRouteImpacts).mockResolvedValue([mockRouteImpact])

    await useCopStore.getState().fetchRouteImpacts()

    expect(useCopStore.getState().routeImpacts).toEqual([mockRouteImpact])
  })

  it("fetchRouteImpacts con error de red no lanza excepción y deja routeImpacts sin cambios", async () => {
    vi.mocked(c2Service.listRouteImpacts).mockRejectedValue(new Error("network error"))

    await expect(useCopStore.getState().fetchRouteImpacts()).resolves.toBeUndefined()
    expect(useCopStore.getState().routeImpacts).toEqual([])
  })

  it("fetchTimeline exitoso actualiza timeline", async () => {
    const timelineItem = { id: "t-1", action: "creado", created_at: "2026-12-01T00:00:00Z" }
    vi.mocked(c2Service.getGlobalTimeline).mockResolvedValue([timelineItem])

    await useCopStore.getState().fetchTimeline()

    expect(useCopStore.getState().timeline).toEqual([timelineItem])
  })

  it("fetchTimeline con error de red no lanza excepción y deja timeline sin cambios", async () => {
    vi.mocked(c2Service.getGlobalTimeline).mockRejectedValue(new Error("network error"))

    await expect(useCopStore.getState().fetchTimeline()).resolves.toBeUndefined()
    expect(useCopStore.getState().timeline).toEqual([])
  })

  it("fetchRecommendations exitoso actualiza recommendations", async () => {
    vi.mocked(c2Service.getRecommendations).mockResolvedValue([mockRecommendation])

    await useCopStore.getState().fetchRecommendations("inc-1")

    expect(c2Service.getRecommendations).toHaveBeenCalledWith("inc-1")
    expect(useCopStore.getState().recommendations).toEqual([mockRecommendation])
  })

  it("fetchRecommendations con error de red no lanza excepción y deja recommendations sin cambios", async () => {
    vi.mocked(c2Service.getRecommendations).mockRejectedValue(new Error("network error"))

    await expect(useCopStore.getState().fetchRecommendations("inc-1")).resolves.toBeUndefined()
    expect(useCopStore.getState().recommendations).toEqual([])
  })

  it("dismissRecommendation con selectedIncident activo refresca las recomendaciones de ese incidente", async () => {
    useCopStore.setState({ selectedIncident: mockIncidentDetail })
    vi.mocked(c2Service.dismissRecommendation).mockResolvedValue(mockRecommendation)
    vi.mocked(c2Service.getRecommendations).mockResolvedValue([])

    await useCopStore.getState().dismissRecommendation("rec-1")

    expect(c2Service.dismissRecommendation).toHaveBeenCalledWith("rec-1")
    expect(c2Service.getRecommendations).toHaveBeenCalledWith(mockIncidentDetail.id)
  })

  it("dismissRecommendation sin selectedIncident no refresca las recomendaciones", async () => {
    vi.mocked(c2Service.dismissRecommendation).mockResolvedValue(mockRecommendation)

    await useCopStore.getState().dismissRecommendation("rec-1")

    expect(c2Service.getRecommendations).not.toHaveBeenCalled()
  })

  it("dismissRecommendation con error de red no lanza excepción", async () => {
    vi.mocked(c2Service.dismissRecommendation).mockRejectedValue(new Error("network error"))

    await expect(useCopStore.getState().dismissRecommendation("rec-1")).resolves.toBeUndefined()
  })

  it("fetchIncidentDetail exitoso actualiza selectedIncident", async () => {
    vi.mocked(c2Service.getIncident).mockResolvedValue(mockIncidentDetail)

    await useCopStore.getState().fetchIncidentDetail("inc-1")

    expect(c2Service.getIncident).toHaveBeenCalledWith("inc-1")
    expect(useCopStore.getState().selectedIncident).toEqual(mockIncidentDetail)
  })

  it("fetchIncidentDetail con error de red no lanza excepción y deja selectedIncident sin cambios", async () => {
    vi.mocked(c2Service.getIncident).mockRejectedValue(new Error("network error"))

    await expect(useCopStore.getState().fetchIncidentDetail("inc-1")).resolves.toBeUndefined()
    expect(useCopStore.getState().selectedIncident).toBeNull()
  })

  it("createIncident exitoso crea el incidente y refresca incidents y kpis", async () => {
    vi.mocked(c2Service.createIncident).mockResolvedValue(mockIncident)
    vi.mocked(c2Service.listIncidents).mockResolvedValue({ incidents: [mockIncident], total: 1, page: 1, page_size: 20 })
    vi.mocked(c2Service.getKpis).mockResolvedValue({
      active_incidents: 1, critical_alerts: 0, new_events_last_hour: 0,
      affected_routes: 0, available_resources: 0, confirmed_incidents: 0,
      evaluating_incidents: 0, active_hotspots: 0,
    })

    await useCopStore.getState().createIncident({ title: "Nuevo incidente" })

    expect(c2Service.createIncident).toHaveBeenCalledWith({ title: "Nuevo incidente" })
    expect(c2Service.listIncidents).toHaveBeenCalled()
    expect(c2Service.getKpis).toHaveBeenCalled()
  })

  it("createIncident con error de red no lanza excepción", async () => {
    vi.mocked(c2Service.createIncident).mockRejectedValue(new Error("network error"))

    await expect(
      useCopStore.getState().createIncident({ title: "Nuevo incidente" })
    ).resolves.toBeUndefined()
  })

  it("confirmIncident exitoso confirma el incidente y refresca incidents y el detalle", async () => {
    vi.mocked(c2Service.confirmIncident).mockResolvedValue(mockIncident)
    vi.mocked(c2Service.listIncidents).mockResolvedValue({ incidents: [], total: 0, page: 1, page_size: 20 })
    vi.mocked(c2Service.getIncident).mockResolvedValue(mockIncidentDetail)

    await useCopStore.getState().confirmIncident("inc-1")

    expect(c2Service.confirmIncident).toHaveBeenCalledWith("inc-1")
    expect(c2Service.getIncident).toHaveBeenCalledWith("inc-1")
  })

  it("confirmIncident con error de red no lanza excepción", async () => {
    vi.mocked(c2Service.confirmIncident).mockRejectedValue(new Error("network error"))

    await expect(useCopStore.getState().confirmIncident("inc-1")).resolves.toBeUndefined()
  })

  it("discardIncident exitoso descarta el incidente, refresca incidents y limpia selectedIncident", async () => {
    useCopStore.setState({ selectedIncident: mockIncidentDetail })
    vi.mocked(c2Service.discardIncident).mockResolvedValue(mockIncident)
    vi.mocked(c2Service.listIncidents).mockResolvedValue({ incidents: [], total: 0, page: 1, page_size: 20 })

    await useCopStore.getState().discardIncident("inc-1")

    expect(c2Service.discardIncident).toHaveBeenCalledWith("inc-1")
    expect(useCopStore.getState().selectedIncident).toBeNull()
  })

  it("discardIncident con error de red no lanza excepción y no limpia selectedIncident", async () => {
    useCopStore.setState({ selectedIncident: mockIncidentDetail })
    vi.mocked(c2Service.discardIncident).mockRejectedValue(new Error("network error"))

    await expect(useCopStore.getState().discardIncident("inc-1")).resolves.toBeUndefined()
    expect(useCopStore.getState().selectedIncident).toEqual(mockIncidentDetail)
  })

  it("closeIncident exitoso cierra el incidente, refresca incidents y limpia selectedIncident", async () => {
    useCopStore.setState({ selectedIncident: mockIncidentDetail })
    vi.mocked(c2Service.closeIncident).mockResolvedValue(mockIncident)
    vi.mocked(c2Service.listIncidents).mockResolvedValue({ incidents: [], total: 0, page: 1, page_size: 20 })

    await useCopStore.getState().closeIncident("inc-1")

    expect(c2Service.closeIncident).toHaveBeenCalledWith("inc-1")
    expect(useCopStore.getState().selectedIncident).toBeNull()
  })

  it("closeIncident con error de red no lanza excepción y no limpia selectedIncident", async () => {
    useCopStore.setState({ selectedIncident: mockIncidentDetail })
    vi.mocked(c2Service.closeIncident).mockRejectedValue(new Error("network error"))

    await expect(useCopStore.getState().closeIncident("inc-1")).resolves.toBeUndefined()
    expect(useCopStore.getState().selectedIncident).toEqual(mockIncidentDetail)
  })

  it("updateIncident exitoso actualiza el incidente y refresca incidents y el detalle", async () => {
    vi.mocked(c2Service.updateIncident).mockResolvedValue(mockIncident)
    vi.mocked(c2Service.listIncidents).mockResolvedValue({ incidents: [], total: 0, page: 1, page_size: 20 })
    vi.mocked(c2Service.getIncident).mockResolvedValue(mockIncidentDetail)

    await useCopStore.getState().updateIncident("inc-1", { title: "Actualizado" })

    expect(c2Service.updateIncident).toHaveBeenCalledWith("inc-1", { title: "Actualizado" })
    expect(c2Service.getIncident).toHaveBeenCalledWith("inc-1")
  })

  it("updateIncident con error de red no lanza excepción", async () => {
    vi.mocked(c2Service.updateIncident).mockRejectedValue(new Error("network error"))

    await expect(
      useCopStore.getState().updateIncident("inc-1", { title: "x" })
    ).resolves.toBeUndefined()
  })

  it("deleteIncident exitoso elimina el incidente, refresca incidents y limpia selectedIncident", async () => {
    useCopStore.setState({ selectedIncident: mockIncidentDetail })
    vi.mocked(c2Service.deleteIncident).mockResolvedValue(undefined)
    vi.mocked(c2Service.listIncidents).mockResolvedValue({ incidents: [], total: 0, page: 1, page_size: 20 })

    await (useCopStore.getState() as unknown as { deleteIncident: (id: string) => Promise<void> }).deleteIncident("inc-1")

    expect(c2Service.deleteIncident).toHaveBeenCalledWith("inc-1")
    expect(useCopStore.getState().selectedIncident).toBeNull()
  })

  it("deleteIncident con error de red no lanza excepción", async () => {
    vi.mocked(c2Service.deleteIncident).mockRejectedValue(new Error("network error"))

    await expect(
      (useCopStore.getState() as unknown as { deleteIncident: (id: string) => Promise<void> }).deleteIncident("inc-1")
    ).resolves.toBeUndefined()
  })

  it("assignIncident exitoso asigna el incidente y refresca incidents y el detalle", async () => {
    vi.mocked(c2Service.assignIncident).mockResolvedValue(undefined)
    vi.mocked(c2Service.listIncidents).mockResolvedValue({ incidents: [], total: 0, page: 1, page_size: 20 })
    vi.mocked(c2Service.getIncident).mockResolvedValue(mockIncidentDetail)

    await useCopStore.getState().assignIncident("inc-1", "analista1")

    expect(c2Service.assignIncident).toHaveBeenCalledWith("inc-1", "analista1")
    expect(c2Service.getIncident).toHaveBeenCalledWith("inc-1")
  })

  it("assignIncident con error de red no lanza excepción", async () => {
    vi.mocked(c2Service.assignIncident).mockRejectedValue(new Error("network error"))

    await expect(
      useCopStore.getState().assignIncident("inc-1", "analista1")
    ).resolves.toBeUndefined()
  })

  it("setLayer(true) agrega el layer a activeLayers", () => {
    useCopStore.getState().setLayer("layer-1", true)

    expect(useCopStore.getState().activeLayers.has("layer-1")).toBe(true)
  })

  it("setLayer(false) elimina el layer de activeLayers", () => {
    useCopStore.setState({ activeLayers: new Set(["layer-1"]) })

    useCopStore.getState().setLayer("layer-1", false)

    expect(useCopStore.getState().activeLayers.has("layer-1")).toBe(false)
  })

  it("addLayer exitoso agrega el layer creado a la lista", async () => {
    vi.mocked(c2Service.createLayer).mockResolvedValue(mockLayerEnabled)

    await useCopStore.getState().addLayer({ name: "Capa Seguridad" })

    expect(useCopStore.getState().layers).toEqual([mockLayerEnabled])
  })

  it("addLayer con error de red no lanza excepción y no modifica la lista", async () => {
    vi.mocked(c2Service.createLayer).mockRejectedValue(new Error("network error"))

    await expect(useCopStore.getState().addLayer({ name: "x" })).resolves.toBeUndefined()
    expect(useCopStore.getState().layers).toEqual([])
  })

  it("updateLayer exitoso reemplaza el layer correspondiente", async () => {
    useCopStore.setState({ layers: [mockLayerEnabled] })
    const updated = { ...mockLayerEnabled, name: "Capa Seguridad Renovada" }
    vi.mocked(c2Service.updateLayer).mockResolvedValue(updated)

    await useCopStore.getState().updateLayer("layer-1", { name: "Capa Seguridad Renovada" })

    expect(useCopStore.getState().layers).toEqual([updated])
  })

  it("updateLayer con error de red no lanza excepción y no modifica la lista", async () => {
    useCopStore.setState({ layers: [mockLayerEnabled] })
    vi.mocked(c2Service.updateLayer).mockRejectedValue(new Error("network error"))

    await expect(
      useCopStore.getState().updateLayer("layer-1", { name: "x" })
    ).resolves.toBeUndefined()
    expect(useCopStore.getState().layers).toEqual([mockLayerEnabled])
  })

  it("removeLayer exitoso elimina el layer de layers y de activeLayers", async () => {
    useCopStore.setState({ layers: [mockLayerEnabled], activeLayers: new Set(["layer-1"]) })
    vi.mocked(c2Service.deleteLayer).mockResolvedValue(undefined)

    await useCopStore.getState().removeLayer("layer-1")

    const state = useCopStore.getState()
    expect(state.layers).toEqual([])
    expect(state.activeLayers.has("layer-1")).toBe(false)
  })

  it("removeLayer con error de red no lanza excepción y no modifica la lista", async () => {
    useCopStore.setState({ layers: [mockLayerEnabled], activeLayers: new Set(["layer-1"]) })
    vi.mocked(c2Service.deleteLayer).mockRejectedValue(new Error("network error"))

    await expect(useCopStore.getState().removeLayer("layer-1")).resolves.toBeUndefined()
    expect(useCopStore.getState().layers).toEqual([mockLayerEnabled])
  })

  it("setFilter actualiza el filtro indicado sin tocar los demás", () => {
    useCopStore.getState().setFilter("region", "Lima")
    useCopStore.getState().setFilter("search", "bloqueo")

    const { filters } = useCopStore.getState()
    expect(filters.region).toBe("Lima")
    expect(filters.search).toBe("bloqueo")
    expect(filters.status).toBe("")
  })

  it("setSelectedIncident actualiza y limpia selectedIncident", () => {
    useCopStore.getState().setSelectedIncident(mockIncidentDetail)
    expect(useCopStore.getState().selectedIncident).toEqual(mockIncidentDetail)

    useCopStore.getState().setSelectedIncident(null)
    expect(useCopStore.getState().selectedIncident).toBeNull()
  })

  it("setWsConnected actualiza wsConnected", () => {
    useCopStore.getState().setWsConnected(true)
    expect(useCopStore.getState().wsConnected).toBe(true)

    useCopStore.getState().setWsConnected(false)
    expect(useCopStore.getState().wsConnected).toBe(false)
  })

  it("addNotification incrementa el contador de notificaciones", () => {
    expect(useCopStore.getState().notifications).toBe(0)

    useCopStore.getState().addNotification()
    useCopStore.getState().addNotification()

    expect(useCopStore.getState().notifications).toBe(2)
  })

  it("fetchAll dispara todas las cargas iniciales del COP", async () => {
    vi.mocked(c2Service.getKpis).mockResolvedValue({
      active_incidents: 0, critical_alerts: 0, new_events_last_hour: 0,
      affected_routes: 0, available_resources: 0, confirmed_incidents: 0,
      evaluating_incidents: 0, active_hotspots: 0,
    })
    vi.mocked(c2Service.listIncidents).mockResolvedValue({ incidents: [], total: 0, page: 1, page_size: 20 })
    vi.mocked(c2Service.getLayers).mockResolvedValue([])
    vi.mocked(c2Service.listResources).mockResolvedValue([])
    vi.mocked(c2Service.listCriticalAssets).mockResolvedValue([])
    vi.mocked(c2Service.listGeofences).mockResolvedValue([])
    vi.mocked(c2Service.listRouteImpacts).mockResolvedValue([])
    vi.mocked(c2Service.getGlobalTimeline).mockResolvedValue([])

    await useCopStore.getState().fetchAll()

    expect(c2Service.getKpis).toHaveBeenCalled()
    expect(c2Service.listIncidents).toHaveBeenCalled()
    expect(c2Service.getLayers).toHaveBeenCalled()
    expect(c2Service.listResources).toHaveBeenCalled()
    expect(c2Service.listCriticalAssets).toHaveBeenCalled()
    expect(c2Service.listGeofences).toHaveBeenCalled()
    expect(c2Service.listRouteImpacts).toHaveBeenCalled()
    expect(c2Service.getGlobalTimeline).toHaveBeenCalled()
  })

  it("reset() devuelve el store a su estado inicial", () => {
    useCopStore.setState({ incidents: [mockIncident], error: "algo previo", notifications: 3 })

    useCopStore.getState().reset()

    const state = useCopStore.getState()
    expect(state.incidents).toEqual([])
    expect(state.error).toBeNull()
    expect(state.notifications).toBe(0)
  })
})
