import { describe, it, expect, beforeEach, vi } from "vitest"
import { importToCop } from "./importToCop"
import { useCopStore } from "../store/useCopStore"

vi.mock("../store/useCopStore", () => ({
  useCopStore: { getState: vi.fn() },
}))

describe("importToCop", () => {
  const createIncident = vi.fn()

  beforeEach(() => {
    vi.clearAllMocks()
    vi.mocked(useCopStore.getState).mockReturnValue({ createIncident } as unknown as ReturnType<typeof useCopStore.getState>)
  })

  it("con los campos mínimos crea el incidente con los defaults esperados y devuelve true", async () => {
    createIncident.mockResolvedValue(undefined)

    const result = await importToCop({
      title: "Bloqueo vial",
      incident_type: "bloqueo_vial",
      severity: "alto",
      lat: -12.05,
      lng: -77.03,
    })

    expect(result).toBe(true)
    expect(createIncident).toHaveBeenCalledWith({
      title: "Bloqueo vial",
      description: "",
      incident_type: "bloqueo_vial",
      severity: "alto",
      lat: -12.05,
      lng: -77.03,
      location_text: "",
      source_url: "",
      external_id: "",
      status: "nuevo",
    })
  })

  it("con todos los campos opcionales presentes los pasa tal cual al store", async () => {
    createIncident.mockResolvedValue(undefined)

    const result = await importToCop({
      title: "Sismo detectado",
      description: "Sismo de magnitud 5.2",
      incident_type: "sismo",
      severity: "medio",
      lat: -9.1,
      lng: -78.5,
      location_text: "Trujillo",
      source_url: "https://igp.gob.pe/sismo-1",
      external_id: "igp-1",
    })

    expect(result).toBe(true)
    expect(createIncident).toHaveBeenCalledWith({
      title: "Sismo detectado",
      description: "Sismo de magnitud 5.2",
      incident_type: "sismo",
      severity: "medio",
      lat: -9.1,
      lng: -78.5,
      location_text: "Trujillo",
      source_url: "https://igp.gob.pe/sismo-1",
      external_id: "igp-1",
      status: "nuevo",
    })
  })

  it("si createIncident lanza una excepción, devuelve false sin propagarla", async () => {
    createIncident.mockRejectedValue(new Error("network error"))

    const result = await importToCop({
      title: "Bloqueo vial",
      incident_type: "bloqueo_vial",
      severity: "alto",
      lat: -12.05,
      lng: -77.03,
    })

    expect(result).toBe(false)
  })
})
