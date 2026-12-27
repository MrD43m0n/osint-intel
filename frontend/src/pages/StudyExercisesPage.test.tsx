import { describe, it, expect, beforeEach, vi } from "vitest"
import { render, screen, waitFor, within } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import { StudyExercisesPage } from "./StudyExercisesPage"
import { studyService } from "../services/study.service"
import { useAuthStore } from "../store/useAuthStore"

vi.mock("../services/study.service", () => ({
  studyService: { templates: vi.fn(), template: vi.fn(), freezeTemplate: vi.fn() },
}))
const mocked = vi.mocked(studyService)
const RESUMEN = { id: 7, codigo: "E05", version: 1, titulo: "Bloqueo", estado: "borrador", integrada: true }
const DETALLE = {
  ...RESUMEN, escenario: "Un camión volcado",
  tareas: [{ orden: 1, tipo: "consulta", perfil: "operador", instruccion: "¿Cuál es el motivo?", modulo: "sutran", guia: "Busca en SUTRAN",
    clave_respuesta: { correcta: "Infraestructura", opciones: ["Humano", "Infraestructura"] } }],
  semillas: [{ clave: "E05-S01", fuente: "SUTRAN (simulado)", contenido: "Vía restringida" }],
  registros_requeridos: [{ clave: "E05-R01", descripcion: "Incidente" }],
  informaciones_requeridas: [{ clave: "E05-I01", descripcion: "Ubicación", plazo_min: 10 }],
}

beforeEach(() => {
  vi.clearAllMocks()
  useAuthStore.setState({ user: { id: 1, username: "obs", email: "", role: "admin" } as never })
  mocked.templates.mockResolvedValue([RESUMEN, { ...RESUMEN, id: 1, codigo: "E01", integrada: false }] as never)
  mocked.template.mockResolvedValue(DETALLE as never)
})

describe("StudyExercisesPage", () => {
  it("un analista no ve los ejercicios ni sus respuestas", () => {
    useAuthStore.setState({ user: { id: 2, username: "op", email: "", role: "analyst" } as never })
    render(<StudyExercisesPage />)
    expect(screen.getByText(/Solo el observador/)).toBeInTheDocument()
    expect(mocked.templates).not.toHaveBeenCalled()
  })

  it("el expediente imprimible lleva datos y alternativas, pero no respuestas ni plazos", async () => {
    render(<StudyExercisesPage />)
    await screen.findByRole("option", { name: /E05/ })
    expect(screen.queryByRole("option", { name: /E01/ })).toBeNull()
    await userEvent.selectOptions(screen.getByLabelText("Ejercicio"), "7")
    const expediente = within(await screen.findByRole("article", { name: "Expediente" }))
    expect(expediente.getByText("Vía restringida", { exact: false })).toBeInTheDocument()
    expect(expediente.getByText("Alternativas: Humano · Infraestructura")).toBeInTheDocument()
    expect(expediente.queryByText(/Respuesta/)).toBeNull()
    expect(expediente.queryByText(/10 min/)).toBeNull()
    expect(screen.getByText("Respuesta: Infraestructura")).toBeInTheDocument()
  })

  it("congela solo después de confirmar", async () => {
    mocked.freezeTemplate.mockResolvedValue({} as never)
    render(<StudyExercisesPage />)
    await screen.findByRole("option", { name: /E05/ })
    await userEvent.selectOptions(screen.getByLabelText("Ejercicio"), "7")
    await userEvent.click(await screen.findByRole("button", { name: "Congelar ejercicio" }))
    expect(mocked.freezeTemplate).not.toHaveBeenCalled()
    await userEvent.click(screen.getByRole("button", { name: "Sí, congelar" }))
    await waitFor(() => expect(mocked.freezeTemplate).toHaveBeenCalledWith(7))
  })
})
