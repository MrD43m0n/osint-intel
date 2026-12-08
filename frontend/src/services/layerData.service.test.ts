import { describe, it, expect, vi, beforeEach } from "vitest"
import { layerDataService } from "./layerData.service"
import { api } from "../utils/api"
import type { LayerGeoFeature } from "./layerData.service"

vi.mock("../utils/api", () => ({
  api: {
    get: vi.fn(),
  },
}))

describe("layerDataService", () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it("fetchData() llama api.get con el endpoint indicado y devuelve el resultado", async () => {
    const mockFeatures: LayerGeoFeature[] = [{ id: "f-1", lat: -12.05, lng: -77.03 }]
    vi.mocked(api.get).mockResolvedValue(mockFeatures)

    const result = await layerDataService.fetchData("/c2/layers/geofences")

    expect(api.get).toHaveBeenCalledWith("/c2/layers/geofences")
    expect(result).toEqual(mockFeatures)
  })

  it("fetchData() con error de red devuelve arreglo vacío sin lanzar excepción", async () => {
    vi.mocked(api.get).mockRejectedValue(new Error("network error"))

    const result = await layerDataService.fetchData("/c2/layers/heatmap")

    expect(result).toEqual([])
  })
})
