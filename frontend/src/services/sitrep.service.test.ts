import { describe, it, expect, vi, beforeEach } from "vitest"
import { sitrepService } from "./sitrep.service"
import { api } from "../utils/api"

vi.mock("../utils/api", () => ({
  api: {
    get: vi.fn(),
    post: vi.fn(),
    downloadFile: vi.fn(),
  },
}))

describe("sitrepService", () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it("listReports() sin parámetros usa el limit por defecto (20)", () => {
    sitrepService.listReports()
    expect(api.get).toHaveBeenCalledWith("/sitrep/reports?limit=20")
  })

  it("listReports() con reportType y limit arma la query string correctamente", () => {
    sitrepService.listReports("regional", 5)
    expect(api.get).toHaveBeenCalledWith("/sitrep/reports?report_type=regional&limit=5")
  })

  it("getReport() llama GET /sitrep/reports/:id", () => {
    sitrepService.getReport("sitrep-1")
    expect(api.get).toHaveBeenCalledWith("/sitrep/reports/sitrep-1")
  })

  it("getReportText() llama GET /sitrep/reports/:id/text", () => {
    sitrepService.getReportText("sitrep-1")
    expect(api.get).toHaveBeenCalledWith("/sitrep/reports/sitrep-1/text")
  })

  it("downloadPdf() llama api.downloadFile con la ruta y el nombre de archivo esperado", () => {
    sitrepService.downloadPdf("sitrep-1")
    expect(api.downloadFile).toHaveBeenCalledWith("/sitrep/reports/sitrep-1/pdf", "sitrep_sitrep-1.txt")
  })

  it("generate() con solo scope no agrega parámetros opcionales", () => {
    sitrepService.generate("regional")
    expect(api.post).toHaveBeenCalledWith("/sitrep/generate?scope=regional")
  })

  it("generate() con todos los parámetros arma la query string completa", () => {
    sitrepService.generate("regional", "Lima", "bloqueo_vial", "inc-1")
    const calledUrl = vi.mocked(api.post).mock.calls[0][0] as string
    expect(calledUrl).toContain("scope=regional")
    expect(calledUrl).toContain("region=Lima")
    expect(calledUrl).toContain("threat_type=bloqueo_vial")
    expect(calledUrl).toContain("incident_id=inc-1")
  })
})
