import { describe, it, expect, beforeEach, vi } from "vitest"
import { render, screen, waitFor } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import { StudyIndicatorsPage } from "./StudyIndicatorsPage"
import { studyService } from "../services/study.service"
import type { StudyResumen } from "../services/study.service"

vi.mock("../services/study.service", () => ({
  studyService: {
    resultsSummary: vi.fn(),
    resultsExercises: vi.fn(),
    resultsProgress: vi.fn(),
    resultsSession: vi.fn(),
    listSessions: vi.fn(),
    downloadCsv: vi.fn(),
  },
}))

const mocked = vi.mocked(studyService)

function resumen(sobrescribir: Partial<StudyResumen> = {}): StudyResumen {
  return {
    registro_min: { pretest: 25.17, postest: 10, variacion_pct: -60.27 },
    integracion_pct: { pretest: 62.5, postest: null, variacion_pct: null },
    consulta_min: { pretest: 15, postest: 8, variacion_pct: -46.67 },
    disponibilidad_pct: { pretest: 50, postest: 100, variacion_pct: 100 },
    n_ejercicios: { pretest: 1, postest: 1 },
    pares_completos: 1,
    demo: true,
    ...sobrescribir,
  }
}

beforeEach(() => {
  vi.clearAllMocks()
  mocked.resultsSummary.mockResolvedValue(resumen())
  mocked.resultsExercises.mockResolvedValue({ items: [] })
  mocked.resultsProgress.mockResolvedValue({ previstas: 4, realizadas: 1, participantes: ["P02"], ejercicios: [] })
  mocked.listSessions.mockResolvedValue([])
  mocked.downloadCsv.mockResolvedValue(undefined)
})

describe("StudyIndicatorsPage", () => {
  it("muestra el resumen por fase con dos decimales y la variación", async () => {
    render(<StudyIndicatorsPage />)
    expect(await screen.findByText("DEMO")).toBeInTheDocument()
    expect(screen.getByText("25.17 min")).toBeInTheDocument()
    expect(screen.getByText("10.00 min")).toBeInTheDocument()
    expect(screen.getByText("-60.27 %")).toBeInTheDocument()
  })

  it("marca como mejora una baja de D1 y muestra guion para lo que no tiene dato", async () => {
    render(<StudyIndicatorsPage />)
    const variacion = await screen.findByLabelText("Variación registro_min")
    expect(variacion.className).toContain("text-green-400")
    expect(screen.getAllByText("—").length).toBeGreaterThan(0)
  })

  it("muestra el avance de la recolección", async () => {
    render(<StudyIndicatorsPage />)
    expect(await screen.findByText(/1 de 4 previstas/)).toBeInTheDocument()
  })

  it("descarga el CSV ancho al pulsar su botón", async () => {
    render(<StudyIndicatorsPage />)
    const user = userEvent.setup()
    await user.click(await screen.findByRole("button", { name: "Descargar CSV ancho" }))
    await waitFor(() => expect(mocked.downloadCsv).toHaveBeenCalledWith("ancho"))
  })

  it("no muestra la etiqueta DEMO cuando no hay datos de demostración", async () => {
    mocked.resultsSummary.mockResolvedValue(resumen({ demo: false }))
    render(<StudyIndicatorsPage />)
    await screen.findByText("25.17 min")
    expect(screen.queryByText("DEMO")).toBeNull()
  })

  it("no muestra el mensaje de vacío mientras carga los valores", async () => {
    mocked.resultsExercises.mockReturnValue(new Promise(() => {}))
    render(<StudyIndicatorsPage />)
    await screen.findByText("25.17 min")
    expect(screen.getByText("Cargando…")).toBeInTheDocument()
    expect(screen.queryByText(/Todavía no hay sesiones cerradas/)).toBeNull()
  })
})
