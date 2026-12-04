import { describe, it, expect, vi, beforeEach } from "vitest"
import { resourcesService } from "./resources.service"
import { api } from "../utils/api"

vi.mock("../utils/api", () => ({
  api: {
    get: vi.fn(),
    post: vi.fn(),
    patch: vi.fn(),
  },
}))

describe("resourcesService", () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it("list() sin parámetros llama GET /c2/resources sin query string", () => {
    resourcesService.list()
    expect(api.get).toHaveBeenCalledWith("/c2/resources")
  })

  it("list() con parámetros arma la query string correctamente", () => {
    resourcesService.list({ status: "disponible", unit_type: "patrulla" })
    expect(api.get).toHaveBeenCalledWith("/c2/resources?status=disponible&unit_type=patrulla")
  })

  it("create() llama POST /c2/resources con el payload recibido", () => {
    const payload = { name: "Patrulla 1", unit_type: "patrulla" }
    resourcesService.create(payload)
    expect(api.post).toHaveBeenCalledWith("/c2/resources", payload)
  })

  it("update() llama PATCH /c2/resources/:id con el payload recibido", () => {
    resourcesService.update("res-1", { status: "en_ruta" })
    expect(api.patch).toHaveBeenCalledWith("/c2/resources/res-1", { status: "en_ruta" })
  })

  it("assign() llama POST con incident_id como query param", () => {
    resourcesService.assign("res-1", "inc-9")
    expect(api.post).toHaveBeenCalledWith("/c2/resources/res-1/assign?incident_id=inc-9")
  })
})
