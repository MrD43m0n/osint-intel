import { describe, it, expect, vi, beforeEach } from "vitest"
import { riskService } from "./risk.service"
import { api } from "../utils/api"

vi.mock("../utils/api", () => ({
  api: {
    get: vi.fn(),
    post: vi.fn(),
  },
}))

describe("riskService", () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it("evaluateRisk() llama POST /c2/risk/evaluate/:incidentId", () => {
    riskService.evaluateRisk("inc-1")
    expect(api.post).toHaveBeenCalledWith("/c2/risk/evaluate/inc-1")
  })

  it("getRiskDetail() llama GET /c2/risk/:incidentId", () => {
    riskService.getRiskDetail("inc-1")
    expect(api.get).toHaveBeenCalledWith("/c2/risk/inc-1")
  })

  it("getHotzones() usa el min_risk por defecto (30) cuando no se indica", () => {
    riskService.getHotzones()
    expect(api.get).toHaveBeenCalledWith("/c2/risk/hotzones?min_risk=30")
  })

  it("getHotzones() usa el min_risk indicado", () => {
    riskService.getHotzones(60)
    expect(api.get).toHaveBeenCalledWith("/c2/risk/hotzones?min_risk=60")
  })

  it("runCorrelation() usa los valores por defecto cuando no se indican parámetros", () => {
    riskService.runCorrelation()
    expect(api.post).toHaveBeenCalledWith(
      "/c2/correlation/run?time_window_minutes=120&distance_km=10&min_similarity=0.45"
    )
  })

  it("listCorrelationGroups() sin filtro no agrega query string", () => {
    riskService.listCorrelationGroups()
    expect(api.get).toHaveBeenCalledWith("/c2/correlation/groups")
  })

  it("listCorrelationGroups() con filtro agrega is_consolidated", () => {
    riskService.listCorrelationGroups(true)
    expect(api.get).toHaveBeenCalledWith("/c2/correlation/groups?is_consolidated=true")
  })

  it("mergeGroup() llama POST /c2/correlation/merge con el groupId", () => {
    riskService.mergeGroup("grp-1")
    expect(api.post).toHaveBeenCalledWith("/c2/correlation/merge?group_id=grp-1")
  })

  it("listCampaigns() llama GET /c2/campaigns", () => {
    riskService.listCampaigns()
    expect(api.get).toHaveBeenCalledWith("/c2/campaigns")
  })

  it("getAlerts() sin severidad no agrega query string", () => {
    riskService.getAlerts()
    expect(api.get).toHaveBeenCalledWith("/c2/alerts")
  })

  it("getAlerts() con severidad agrega el filtro", () => {
    riskService.getAlerts("critico")
    expect(api.get).toHaveBeenCalledWith("/c2/alerts?severity=critico")
  })

  it("getDecisions() sin incidentId no agrega query string", () => {
    riskService.getDecisions()
    expect(api.get).toHaveBeenCalledWith("/c2/decisions")
  })

  it("getDecisions() con incidentId agrega el filtro", () => {
    riskService.getDecisions("inc-1")
    expect(api.get).toHaveBeenCalledWith("/c2/decisions?incident_id=inc-1")
  })
})
