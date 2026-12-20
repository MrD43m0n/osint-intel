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

  it("fetchData() quita el prefijo /api de source_endpoint para no pedir /api/api/...", async () => {
    vi.mocked(api.get).mockResolvedValue([])

    await layerDataService.fetchData("/api/sutran/alertas")

    expect(api.get).toHaveBeenCalledWith("/sutran/alertas")
  })

  it("fetchData() desenvuelve {reportes:[...]} (sismos) en lugar de tratarlo como lista", async () => {
    vi.mocked(api.get).mockResolvedValue({ reportes: [{ latitud: -12, longitud: -77 }] })

    const result = await layerDataService.fetchData("/api/sismos/reportes")

    expect(result).toEqual([{ latitud: -12, longitud: -77 }])
  })

  it("fetchData() une los buckets de SUTRAN (normal, restringido, interrumpido)", async () => {
    vi.mocked(api.get).mockResolvedValue({
      normal: [{ id: 1 }],
      restringido: [{ id: 2 }],
      interrumpido: [],
      total_alertas: 2,
    })

    const result = await layerDataService.fetchData("/api/sutran/alertas")

    expect(result).toEqual([{ id: 1 }, { id: 2 }])
  })

  it("fetchData() devuelve [] para un objeto sin listas (sin lanzar)", async () => {
    vi.mocked(api.get).mockResolvedValue({ total_alertas: 0 })

    const result = await layerDataService.fetchData("/api/sutran/alertas")

    expect(result).toEqual([])
  })
})
