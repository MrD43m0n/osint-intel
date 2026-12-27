import { describe, it, expect, beforeEach, afterEach, vi } from "vitest"
import { act, render, screen, waitFor } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import { MemoryRouter, useLocation } from "react-router-dom"
import { StudyTaskPanel } from "./StudyTaskPanel"
import { studyService } from "../../services/study.service"
import type { StudySessionTaskView, StudySessionView } from "../../services/study.service"
import { useAuthStore } from "../../store/useAuthStore"
import { recargarEn } from "../../services/studyExecution"

vi.mock("../../services/study.service", () => ({
  studyService: { status: vi.fn(), mySession: vi.fn(), start: vi.fn(), startTask: vi.fn(), finishTask: vi.fn() },
}))
vi.mock("../../services/studyExecution", async (original) => ({ ...(await original<object>()), recargarEn: vi.fn() }))
const mocked = vi.mocked(studyService)

function tarea(cambios: Partial<StudySessionTaskView> = {}): StudySessionTaskView {
  return {
    id: 11, orden: 1, tipo: "registro", perfil: "operador", instruccion: "Registra la interrupción", guia: "Abre SUTRAN",
    modulo: "sutran", accion: "importar_fuente", estado: "pendiente", inicio: null, fin: null, duracion_seg: null,
    correcta_final: null, ...cambios,
  }
}
function sesion(cambios: Partial<StudySessionView> = {}): StudySessionView {
  return {
    id: 5, codigo: "E01", template_id: 1, version: 3, fase: "postest", participante_codigo: "P02", oficial_codigo: null,
    observador: "admin", modo_captura: "sistema", estado: "en_curso", demo: false, region: null, titulo: "Huaico",
    escenario: "Tras lluvias intensas", integrada: true, inicio: "2026-12-01T09:00:00", fin: null,
    ahora: "2026-12-01T09:05:00", tareas: [tarea()], ...cambios,
  }
}
const Ruta = () => <output aria-label="ruta">{useLocation().pathname}</output>
const montar = () => render(<MemoryRouter initialEntries={["/noticias"]}><StudyTaskPanel /><Ruta /></MemoryRouter>)

beforeEach(() => {
  vi.clearAllMocks()
  mocked.status.mockResolvedValue({ enabled: true, version: "1" })
  mocked.mySession.mockResolvedValue(sesion())
  useAuthStore.setState({ user: { id: 1, username: "op", email: "", role: "analyst" } as never })
})
afterEach(() => vi.useRealTimers())

describe("StudyTaskPanel", () => {
  it("no aparece sin sesión asignada, con el módulo apagado ni para otros roles", async () => {
    mocked.mySession.mockResolvedValue(null)
    const a = montar()
    await waitFor(() => expect(mocked.mySession).toHaveBeenCalled())
    expect(screen.queryByLabelText("Ejercicio del estudio")).toBeNull()
    a.unmount()

    mocked.mySession.mockClear()
    mocked.status.mockResolvedValue({ enabled: false, version: "1" })
    const b = montar()
    await waitFor(() => expect(mocked.status).toHaveBeenCalledTimes(2))
    b.unmount()

    useAuthStore.setState({ user: { id: 1, username: "ad", email: "", role: "admin" } as never })
    montar()
    expect(mocked.mySession).not.toHaveBeenCalled()
  })

  it("al iniciar el ejercicio recarga la aplicación en el COP, ya con el escenario", async () => {
    mocked.mySession.mockResolvedValue(sesion({ estado: "preparada", inicio: null }))
    mocked.start.mockResolvedValue(sesion())
    montar()
    expect(await screen.findByText("Tras lluvias intensas")).toBeInTheDocument()
    await userEvent.click(screen.getByRole("button", { name: "Iniciar ejercicio" }))
    expect(await screen.findByRole("button", { name: "Iniciar tarea" })).toBeInTheDocument()
    expect(recargarEn).toHaveBeenCalledExactlyOnceWith("/cop")
  })

  it("la instrucción aparece al iniciar la tarea, con el módulo y el tiempo del servidor", async () => {
    mocked.startTask.mockResolvedValue(sesion({ tareas: [tarea({ estado: "en_curso", inicio: "2026-12-01T09:04:18" })] }))
    montar()
    await screen.findByRole("button", { name: "Iniciar tarea" })
    expect(screen.queryByText("Registra la interrupción")).toBeNull()
    await userEvent.click(screen.getByRole("button", { name: "Iniciar tarea" }))
    expect(await screen.findByText("Registra la interrupción")).toBeInTheDocument()
    expect(mocked.startTask).toHaveBeenCalledWith(5, 11)
    expect(screen.getByLabelText("Tiempo de la tarea")).toHaveTextContent(/00:4[23]/)
    await userEvent.click(screen.getByRole("button", { name: "Ir a SUTRAN" }))
    expect(screen.getByLabelText("ruta")).toHaveTextContent("/sutran")
  })

  it("si el servidor no encontró la acción, lo avisa y la tarea sigue", async () => {
    mocked.mySession.mockResolvedValue(sesion({ tareas: [tarea({ estado: "en_curso", inicio: "2026-12-01T09:04:18" })] }))
    mocked.finishTask.mockRejectedValue({ detail: "el sistema no encontró ninguna acción" })
    montar()
    await userEvent.click(await screen.findByRole("button", { name: "Terminé" }))
    expect(await screen.findByRole("alert")).toHaveTextContent("no encontró ninguna acción")
    expect(screen.getByText("Registra la interrupción")).toBeInTheDocument()
  })

  it("una consulta exige respuesta y la envía", async () => {
    mocked.mySession.mockResolvedValue(sesion({ tareas: [tarea({
      accion: "consulta", tipo: "consulta", estado: "en_curso", inicio: "2026-12-01T09:04:18", opciones: ["Ñaña", "Pedregal"] })] }))
    mocked.finishTask.mockResolvedValue(sesion({ tareas: [tarea({ estado: "completada" })] }))
    montar()
    const boton = await screen.findByRole("button", { name: "Terminé" })
    expect(boton).toBeDisabled()
    await userEvent.click(screen.getByLabelText("Pedregal"))
    await userEvent.click(boton)
    expect(mocked.finishTask).toHaveBeenCalledWith(5, 11, { incompleta: false, respuesta: "Pedregal" })
    expect(await screen.findByText(/Terminaste todas las tareas/)).toBeInTheDocument()
  })

  it("marcar incompleta exige motivo", async () => {
    mocked.mySession.mockResolvedValue(sesion({ tareas: [tarea({ estado: "en_curso", inicio: "2026-12-01T09:04:18" })] }))
    mocked.finishTask.mockResolvedValue(sesion({ tareas: [tarea({ estado: "incompleta" })] }))
    montar()
    await userEvent.click(await screen.findByLabelText("No pude completarla"))
    expect(screen.getByRole("button", { name: "Terminé" })).toBeDisabled()
    await userEvent.type(screen.getByLabelText("Motivo"), "no lo encontré")
    await userEvent.click(screen.getByRole("button", { name: "Terminé" }))
    expect(mocked.finishTask).toHaveBeenCalledWith(5, 11, { incompleta: true, motivo: "no lo encontré" })
  })

  it("cuando se cierra el ejercicio el panel desaparece solo", async () => {
    vi.useFakeTimers()
    montar()
    await act(async () => { await vi.advanceTimersByTimeAsync(10) })
    expect(screen.getByLabelText("Ejercicio del estudio")).toBeInTheDocument()
    mocked.mySession.mockResolvedValue(null)
    await act(async () => { await vi.advanceTimersByTimeAsync(10_000) })
    expect(screen.queryByLabelText("Ejercicio del estudio")).toBeNull()
    expect(recargarEn).toHaveBeenCalledExactlyOnceWith("/cop")
  })
})
