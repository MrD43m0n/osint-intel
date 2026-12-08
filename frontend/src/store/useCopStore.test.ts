import { describe, it, expect, beforeEach, vi } from "vitest"
import { useCopStore } from "./useCopStore"
import { c2Service } from "../services/c2.service"
import type { CopIncident, CopKpiData, CopCriticalAsset } from "../types/cop"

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

  it("reset() devuelve el store a su estado inicial", () => {
    useCopStore.setState({ incidents: [mockIncident], error: "algo previo", notifications: 3 })

    useCopStore.getState().reset()

    const state = useCopStore.getState()
    expect(state.incidents).toEqual([])
    expect(state.error).toBeNull()
    expect(state.notifications).toBe(0)
  })
})
