import { describe, it, expect, beforeEach, vi } from "vitest"
import { useRiskStore } from "./useRiskStore"
import { riskService } from "../services/risk.service"
import type { RiskEvaluationResponse, Hotzone, CampaignDetection } from "../services/risk.service"

vi.mock("../services/risk.service", () => ({
  riskService: {
    evaluateRisk: vi.fn(),
    getHotzones: vi.fn(),
    listCampaigns: vi.fn(),
    runCorrelation: vi.fn(),
  },
}))

const mockEvaluation: RiskEvaluationResponse = {
  incident_id: "inc-1",
  risk_score: 72,
  severity: "alto",
  confidence: 0.9,
  risk_summary: "Riesgo elevado por concentración de reportes",
  recommendation: "Desplegar unidad cercana",
  signals: {
    frecuencia: { score: 0.8, weight: 0.5, reason: "múltiples reportes", evidence: ["ev1"] },
  },
}

const mockHotzones: Hotzone[] = [
  {
    lat: -12.05,
    lng: -77.03,
    region: "Lima",
    incident_count: 4,
    avg_risk_score: 55,
    max_severity: "alto",
    top_types: ["bloqueo_vial"],
  },
]

const mockCampaigns: CampaignDetection[] = [
  {
    id: "camp-1",
    campaign_risk: "alto",
    coordinated_behavior_score: 0.7,
    event_ids: ["ev-1", "ev-2"],
    incident_ids: ["inc-1"],
    source_count: 3,
    is_reviewed: false,
  },
]

describe("useRiskStore", () => {
  beforeEach(() => {
    useRiskStore.getState().reset()
    vi.clearAllMocks()
  })

  it("evaluateRisk exitoso actualiza currentRisk y apaga isLoading", async () => {
    vi.mocked(riskService.evaluateRisk).mockResolvedValue(mockEvaluation)

    await useRiskStore.getState().evaluateRisk("inc-1")

    const state = useRiskStore.getState()
    expect(state.currentRisk?.incident_id).toBe("inc-1")
    expect(state.currentRisk?.risk_score).toBe(72)
    expect(state.currentRisk?.signals).toEqual([
      { signal_name: "frecuencia", score: 0.8, weight: 0.5, reason: "múltiples reportes", evidence: ["ev1"] },
    ])
    expect(state.isLoading).toBe(false)
    expect(state.error).toBeNull()
  })

  it("evaluateRisk con error de red setea error sin excepción no controlada", async () => {
    vi.mocked(riskService.evaluateRisk).mockRejectedValue(new Error("network error"))

    await expect(useRiskStore.getState().evaluateRisk("inc-1")).resolves.toBeUndefined()

    const state = useRiskStore.getState()
    expect(state.error).toBe("network error")
    expect(state.isLoading).toBe(false)
    expect(state.currentRisk).toBeNull()
  })

  it("fetchHotzones exitoso actualiza hotzones usando el minRisk del filtro por defecto", async () => {
    vi.mocked(riskService.getHotzones).mockResolvedValue(mockHotzones)

    await useRiskStore.getState().fetchHotzones()

    expect(riskService.getHotzones).toHaveBeenCalledWith(30)
    expect(useRiskStore.getState().hotzones).toEqual(mockHotzones)
  })

  it("fetchHotzones con error de red no lanza excepción y deja hotzones sin cambios", async () => {
    vi.mocked(riskService.getHotzones).mockRejectedValue(new Error("network error"))

    await expect(useRiskStore.getState().fetchHotzones(50)).resolves.toBeUndefined()
    expect(useRiskStore.getState().hotzones).toEqual([])
  })

  it("fetchCampaigns exitoso actualiza campaigns", async () => {
    vi.mocked(riskService.listCampaigns).mockResolvedValue(mockCampaigns)

    await useRiskStore.getState().fetchCampaigns()

    expect(useRiskStore.getState().campaigns).toEqual(mockCampaigns)
  })

  it("runCorrelation exitoso devuelve true", async () => {
    vi.mocked(riskService.runCorrelation).mockResolvedValue({ groups_created: 2, groups: [] })

    const result = await useRiskStore.getState().runCorrelation(60, 5)

    expect(riskService.runCorrelation).toHaveBeenCalledWith(60, 5)
    expect(result).toBe(true)
  })

  it("runCorrelation con error de red devuelve false sin lanzar excepción", async () => {
    vi.mocked(riskService.runCorrelation).mockRejectedValue(new Error("network error"))

    const result = await useRiskStore.getState().runCorrelation()

    expect(result).toBe(false)
  })

  it("reset() devuelve el store a su estado inicial", () => {
    useRiskStore.setState({ hotzones: mockHotzones, error: "algo previo" })

    useRiskStore.getState().reset()

    const state = useRiskStore.getState()
    expect(state.hotzones).toEqual([])
    expect(state.error).toBeNull()
  })
})
