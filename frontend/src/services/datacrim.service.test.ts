import { describe, it, expect, vi, beforeEach } from "vitest"
import { datacrimService } from "./datacrim.service"
import { api } from "../utils/api"

vi.mock("../utils/api", () => ({
  api: {
    get: vi.fn(),
  },
}))

describe("datacrimService", () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it("getStats() llama GET /datacrim/stats", () => {
    datacrimService.getStats()
    expect(api.get).toHaveBeenCalledWith("/datacrim/stats")
  })

  it("getHeatmap() sin parámetros no agrega query string", () => {
    datacrimService.getHeatmap()
    expect(api.get).toHaveBeenCalledWith("/datacrim/heatmap")
  })

  it("getHeatmap() con todos los filtros arma la query string completa", () => {
    datacrimService.getHeatmap({ year: 2026, month: 11, crime_type: "robo", region: "Lima" })
    expect(api.get).toHaveBeenCalledWith(
      "/datacrim/heatmap?year=2026&month=11&crime_type=robo&region=Lima"
    )
  })

  it("getHeatmap() con filtro parcial solo agrega los parámetros provistos", () => {
    datacrimService.getHeatmap({ region: "Cusco" })
    expect(api.get).toHaveBeenCalledWith("/datacrim/heatmap?region=Cusco")
  })
})
