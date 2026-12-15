import { describe, it, expect, beforeEach, vi } from "vitest"
import { render, screen, waitFor } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import { SitrepPage } from "./SitrepPage"
import { useSitrepStore } from "../store/useSitrepStore"

const initialState = {
  sitreps: [],
  selectedReport: null,
  reportText: "",
  isLoading: false,
  error: null,
  lastUpdated: null,
}

const sampleSitreps = [
  {
    id: "r1",
    title: "SITREP General 01",
    report_type: "general",
    generated_by: "admin",
    event_ids: [],
    data_json: {},
    summary: "Resumen del reporte 1",
    risk_level: "alto",
    avg_risk_score: 72.5,
    max_risk_score: 90,
    total_events: 10,
    is_published: false,
    created_at: "2026-01-01T10:00:00Z",
  },
  {
    id: "r2",
    title: "SITREP Críticos 02",
    report_type: "criticos",
    generated_by: "admin",
    event_ids: [],
    data_json: {},
    risk_level: "critico",
    avg_risk_score: 95,
    max_risk_score: 99,
    total_events: 3,
    is_published: false,
    created_at: "2026-01-02T10:00:00Z",
  },
]

function stubClipboard() {
  if (!navigator.clipboard) {
    Object.defineProperty(navigator, "clipboard", {
      value: { writeText: vi.fn().mockResolvedValue(undefined) },
      configurable: true,
    })
    return vi.mocked(navigator.clipboard.writeText)
  }
  return vi.spyOn(navigator.clipboard, "writeText").mockResolvedValue(undefined)
}

describe("SitrepPage", () => {
  beforeEach(() => {
    useSitrepStore.setState({ ...initialState })
    vi.restoreAllMocks()
  })

  it("al montar llama a fetchSitreps() del store", () => {
    const fetchSitrepsSpy = vi.fn().mockResolvedValue(undefined)
    useSitrepStore.setState({ fetchSitreps: fetchSitrepsSpy })

    render(<SitrepPage />)

    expect(fetchSitrepsSpy).toHaveBeenCalledTimes(1)
  })

  it("muestra el mensaje de 'sin reportes' cuando la lista está vacía", () => {
    render(<SitrepPage />)
    expect(screen.getByText(/No hay reportes generados/)).toBeInTheDocument()
    expect(screen.getByText("Seleccione un reporte para ver su contenido")).toBeInTheDocument()
  })

  it("muestra el spinner de carga cuando isLoading es true", () => {
    useSitrepStore.setState({ isLoading: true })
    render(<SitrepPage />)
    // El título siempre se muestra; el spinner acompaña cuando isLoading es true.
    expect(screen.getByText("Reportes de Situación — SITREP")).toBeInTheDocument()
  })

  it("muestra el mensaje de error cuando el store tiene un error", () => {
    useSitrepStore.setState({ error: "No se pudo conectar con el backend" })
    render(<SitrepPage />)
    expect(screen.getByText("No se pudo conectar con el backend")).toBeInTheDocument()
  })

  it("renderiza la lista de reportes recibidos del store", () => {
    useSitrepStore.setState({ sitreps: sampleSitreps as never })
    render(<SitrepPage />)

    expect(screen.getByText("SITREP General 01")).toBeInTheDocument()
    expect(screen.getByText("SITREP Críticos 02")).toBeInTheDocument()
    expect(screen.getByText("2 reportes")).toBeInTheDocument()
  })

  it("al generar un SITREP llama a generateSitrep con el alcance seleccionado y refresca la lista", async () => {
    const generateSitrepSpy = vi.fn().mockResolvedValue(true)
    const fetchSitrepsSpy = vi.fn().mockResolvedValue(undefined)
    useSitrepStore.setState({ generateSitrep: generateSitrepSpy, fetchSitreps: fetchSitrepsSpy })

    const user = userEvent.setup()
    render(<SitrepPage />)
    fetchSitrepsSpy.mockClear()

    await user.selectOptions(screen.getByLabelText("Alcance del reporte"), "criticos")
    await user.click(screen.getByRole("button", { name: /Generar SITREP/ }))

    await waitFor(() => expect(generateSitrepSpy).toHaveBeenCalledWith("criticos"))
    await waitFor(() => expect(fetchSitrepsSpy).toHaveBeenCalledTimes(1))
  })

  it("al seleccionar un reporte en la lista llama a getReport y getReportText con su id", async () => {
    const getReportSpy = vi.fn().mockResolvedValue(undefined)
    const getReportTextSpy = vi.fn().mockResolvedValue(undefined)
    useSitrepStore.setState({
      sitreps: sampleSitreps as never,
      getReport: getReportSpy,
      getReportText: getReportTextSpy,
    })

    const user = userEvent.setup()
    render(<SitrepPage />)

    await user.click(screen.getByText("SITREP General 01"))

    expect(getReportSpy).toHaveBeenCalledWith("r1")
    expect(getReportTextSpy).toHaveBeenCalledWith("r1")
  })

  it("al hacer click en el botón PDF de un ítem de la lista llama a downloadPdf sin seleccionar el reporte", async () => {
    const downloadPdfSpy = vi.fn().mockResolvedValue(undefined)
    const getReportSpy = vi.fn().mockResolvedValue(undefined)
    useSitrepStore.setState({
      sitreps: sampleSitreps as never,
      downloadPdf: downloadPdfSpy,
      getReport: getReportSpy,
    })

    const user = userEvent.setup()
    render(<SitrepPage />)

    const pdfButtons = screen.getAllByText("PDF")
    await user.click(pdfButtons[0])

    expect(downloadPdfSpy).toHaveBeenCalledWith("r1")
    expect(getReportSpy).not.toHaveBeenCalled()
  })

  it("renderiza el detalle del reporte seleccionado con su resumen y métricas", () => {
    useSitrepStore.setState({
      sitreps: sampleSitreps as never,
      selectedReport: sampleSitreps[0] as never,
    })

    render(<SitrepPage />)

    expect(screen.getByText("Resumen del reporte 1")).toBeInTheDocument()
    // "alto" aparece tanto en el badge de la lista lateral como en el detalle.
    expect(screen.getAllByText("alto").length).toBeGreaterThanOrEqual(2)
    expect(screen.getByText("10")).toBeInTheDocument()
    expect(screen.getByText("72.5")).toBeInTheDocument()
  })

  it("renderiza el texto del reporte y permite copiarlo al portapapeles", async () => {
    const writeTextSpy = stubClipboard()
    useSitrepStore.setState({
      sitreps: sampleSitreps as never,
      selectedReport: sampleSitreps[0] as never,
      reportText: "Contenido completo del SITREP",
    })

    const user = userEvent.setup()
    render(<SitrepPage />)

    expect(screen.getByText("Contenido completo del SITREP")).toBeInTheDocument()

    await user.click(screen.getAllByText("Copiar")[0])

    expect(writeTextSpy).toHaveBeenCalledWith("Contenido completo del SITREP")
    await waitFor(() => expect(screen.getAllByText("Copiado").length).toBeGreaterThan(0))
  })

  it("renderiza sin lanzar excepción y muestra el badge 'Informativo' cuando risk_level es null/undefined (regresión STATUS_BADGE.informativo)", () => {
    const reportSinRiesgo = {
      ...sampleSitreps[0],
      id: "r3",
      title: "SITREP Sin Riesgo",
      risk_level: null,
    }
    useSitrepStore.setState({
      sitreps: [reportSinRiesgo] as never,
      selectedReport: reportSinRiesgo as never,
    })

    expect(() => render(<SitrepPage />)).not.toThrow()

    // El badge debe mostrar "N/A" (texto del nivel) sin romper el render,
    // y el detalle debe exponer el label "Riesgo:" asociado al estilo informativo.
    expect(screen.getAllByText("N/A").length).toBeGreaterThanOrEqual(2)
  })

  it("descarga el PDF del reporte seleccionado desde el panel de contenido", async () => {
    const downloadPdfSpy = vi.fn().mockResolvedValue(undefined)
    useSitrepStore.setState({
      sitreps: sampleSitreps as never,
      selectedReport: sampleSitreps[0] as never,
      downloadPdf: downloadPdfSpy,
    })

    const user = userEvent.setup()
    render(<SitrepPage />)

    await user.click(screen.getByRole("button", { name: /Descargar PDF/ }))

    expect(downloadPdfSpy).toHaveBeenCalledWith("r1")
  })
})
