import { describe, it, expect, beforeEach, vi } from "vitest"
import { useSitrepStore } from "./useSitrepStore"
import { sitrepService } from "../services/sitrep.service"
import type { SitrepReport } from "../services/sitrep.service"

vi.mock("../services/sitrep.service", () => ({
  sitrepService: {
    listReports: vi.fn(),
    getReport: vi.fn(),
    getReportText: vi.fn(),
    generate: vi.fn(),
    downloadPdf: vi.fn(),
  },
}))

const mockReport: SitrepReport = {
  id: "sitrep-1",
  title: "SITREP Lima Norte",
  report_type: "regional",
  generated_by: "analista1",
  event_ids: ["ev-1", "ev-2"],
  data_json: {},
  summary: "Resumen de la situación",
  risk_level: "alto",
  avg_risk_score: 60,
  max_risk_score: 80,
  total_events: 2,
  is_published: false,
  created_at: "2026-12-01T00:00:00Z",
}

describe("useSitrepStore", () => {
  beforeEach(() => {
    useSitrepStore.getState().reset()
    vi.clearAllMocks()
  })

  it("fetchSitreps exitoso actualiza sitreps y lastUpdated, apaga isLoading", async () => {
    vi.mocked(sitrepService.listReports).mockResolvedValue([mockReport])

    await useSitrepStore.getState().fetchSitreps()

    const state = useSitrepStore.getState()
    expect(state.sitreps).toEqual([mockReport])
    expect(state.isLoading).toBe(false)
    expect(state.error).toBeNull()
    expect(state.lastUpdated).not.toBeNull()
  })

  it("fetchSitreps con error de red setea error sin excepción no controlada", async () => {
    vi.mocked(sitrepService.listReports).mockRejectedValue(new Error("network error"))

    await expect(useSitrepStore.getState().fetchSitreps()).resolves.toBeUndefined()

    const state = useSitrepStore.getState()
    expect(state.error).toBe("network error")
    expect(state.isLoading).toBe(false)
    expect(state.sitreps).toEqual([])
  })

  it("getReport exitoso actualiza selectedReport", async () => {
    vi.mocked(sitrepService.getReport).mockResolvedValue(mockReport)

    await useSitrepStore.getState().getReport("sitrep-1")

    expect(sitrepService.getReport).toHaveBeenCalledWith("sitrep-1")
    const state = useSitrepStore.getState()
    expect(state.selectedReport).toEqual(mockReport)
    expect(state.isLoading).toBe(false)
  })

  it("getReport con error de red setea error y deja selectedReport sin cambios", async () => {
    vi.mocked(sitrepService.getReport).mockRejectedValue(new Error("network error"))

    await expect(useSitrepStore.getState().getReport("sitrep-1")).resolves.toBeUndefined()

    const state = useSitrepStore.getState()
    expect(state.error).toBe("network error")
    expect(state.selectedReport).toBeNull()
  })

  it("getReportText exitoso actualiza reportText", async () => {
    vi.mocked(sitrepService.getReportText).mockResolvedValue({
      text: "Texto completo del reporte",
      id: "sitrep-1",
      title: "SITREP Lima Norte",
    })

    await useSitrepStore.getState().getReportText("sitrep-1")

    expect(useSitrepStore.getState().reportText).toBe("Texto completo del reporte")
  })

  it("getReportText con error de red no lanza excepción y deja reportText sin cambios", async () => {
    vi.mocked(sitrepService.getReportText).mockRejectedValue(new Error("network error"))

    await expect(useSitrepStore.getState().getReportText("sitrep-1")).resolves.toBeUndefined()
    expect(useSitrepStore.getState().reportText).toBe("")
  })

  it("generateSitrep exitoso llama al servicio con los parámetros, refresca la lista y devuelve true", async () => {
    vi.mocked(sitrepService.generate).mockResolvedValue(mockReport)
    vi.mocked(sitrepService.listReports).mockResolvedValue([mockReport])

    const result = await useSitrepStore
      .getState()
      .generateSitrep("regional", "Lima", "bloqueo_vial", "inc-1")

    expect(sitrepService.generate).toHaveBeenCalledWith("regional", "Lima", "bloqueo_vial", "inc-1")
    expect(result).toBe(true)
    expect(sitrepService.listReports).toHaveBeenCalled()
  })

  it("generateSitrep con error de red devuelve false sin lanzar excepción", async () => {
    vi.mocked(sitrepService.generate).mockRejectedValue(new Error("network error"))

    const result = await useSitrepStore.getState().generateSitrep("regional")

    expect(result).toBe(false)
  })

  it("downloadPdf exitoso llama al servicio sin alterar el estado", async () => {
    vi.mocked(sitrepService.downloadPdf).mockResolvedValue(undefined)

    await useSitrepStore.getState().downloadPdf("sitrep-1")

    expect(sitrepService.downloadPdf).toHaveBeenCalledWith("sitrep-1")
  })

  it("downloadPdf con error de red no lanza excepción", async () => {
    vi.mocked(sitrepService.downloadPdf).mockRejectedValue(new Error("network error"))

    await expect(useSitrepStore.getState().downloadPdf("sitrep-1")).resolves.toBeUndefined()
  })

  it("clearSelection() limpia selectedReport y reportText", () => {
    useSitrepStore.setState({ selectedReport: mockReport, reportText: "algo" })

    useSitrepStore.getState().clearSelection()

    const state = useSitrepStore.getState()
    expect(state.selectedReport).toBeNull()
    expect(state.reportText).toBe("")
  })

  it("reset() devuelve el store a su estado inicial", () => {
    useSitrepStore.setState({ sitreps: [mockReport], error: "algo previo" })

    useSitrepStore.getState().reset()

    const state = useSitrepStore.getState()
    expect(state.sitreps).toEqual([])
    expect(state.error).toBeNull()
  })
})
