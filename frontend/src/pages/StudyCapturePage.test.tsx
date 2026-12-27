import { describe, it, expect, beforeEach, vi } from "vitest"
import { render, screen, waitFor } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import { StudyCapturePage } from "./StudyCapturePage"
import { studyService } from "../services/study.service"
import { useAuthStore } from "../store/useAuthStore"
import type { StudySessionView } from "../services/study.service"

vi.mock("../services/study.service", () => ({
  studyService: {
    status: vi.fn(),
    templates: vi.fn(),
    participants: vi.fn(),
    createSession: vi.fn(),
    getSession: vi.fn(),
    loadManual: vi.fn(),
    close: vi.fn(),
  },
}))

const mocked = vi.mocked(studyService)

const sesionAbierta: StudySessionView = {
  id: 3, codigo: "E01", template_id: 1, version: 1, fase: "pretest", participante_codigo: "P01",
  oficial_codigo: null, observador: "admin", modo_captura: "manual", estado: "preparada",
  demo: false, region: "EST-S003", inicio: null, fin: null,
  tareas: [{ id: 1, orden: 1, tipo: "registro", perfil: "operador", instruccion: "x", estado: "pendiente",
    inicio: null, fin: null, duracion_seg: null, correcta_final: null }],
  registros: [{ id: 2, clave: "E01-R01", descripcion: "Deslizamiento", fuente_origen: "E01-S01", integrado_final: null }],
  infos: [{ id: 3, clave: "E01-I01", descripcion: "Informe", plazo_min: 10, minuto_disponible: null,
    a_tiempo: null, confirmado_por: null }],
}

function comoRol(role: string) {
  useAuthStore.setState({ user: { id: 1, username: "obs", email: "", role } as never })
}

beforeEach(() => {
  vi.clearAllMocks()
  mocked.status.mockResolvedValue({ enabled: true, version: "1.0.0" })
  mocked.templates.mockResolvedValue([
    { id: 1, codigo: "E01", version: 1, titulo: "Corte de vía", estado: "congelado",
      n_tareas: 1, n_registros: 1, n_informaciones: 1 },
  ])
  mocked.participants.mockResolvedValue([
    { codigo: "P01", perfil: "operador", grado: null, activo: true },
    { codigo: "P09", perfil: "oficial", grado: null, activo: true },
  ])
})

describe("StudyCapturePage", () => {
  it("solo el observador ve el formulario", async () => {
    comoRol("analyst")
    render(<StudyCapturePage />)
    expect(await screen.findByText(/Solo el observador/)).toBeInTheDocument()
    expect(screen.queryByRole("form", { name: "Abrir sesión de pretest" })).toBeNull()
  })

  it("informa cuando el módulo está desactivado", async () => {
    comoRol("admin")
    mocked.status.mockResolvedValue({ enabled: false, version: "1.0.0" })
    render(<StudyCapturePage />)
    expect(await screen.findByText(/desactivado/)).toBeInTheDocument()
  })

  it("abre una sesión de pretest y muestra sus fichas", async () => {
    comoRol("admin")
    mocked.createSession.mockResolvedValue(sesionAbierta)
    render(<StudyCapturePage />)
    const user = userEvent.setup()

    await user.selectOptions(await screen.findByRole("combobox", { name: /Ejercicio/ }), "1")
    await user.selectOptions(screen.getByRole("combobox", { name: /Participante/ }), "P01")
    await user.click(screen.getByRole("button", { name: "Abrir sesión" }))

    await waitFor(() => expect(mocked.createSession).toHaveBeenCalled())
    expect(mocked.createSession.mock.calls[0][0]).toMatchObject({
      template_id: 1, fase: "pretest", participante_codigo: "P01", modo_captura: "manual", demo: false,
    })
    expect(await screen.findByText("EST-S003")).toBeInTheDocument()
    expect(screen.getByRole("button", { name: "Guardar fichas" })).toBeInTheDocument()
  })

  it("no envía las fichas si faltan datos y las señala", async () => {
    comoRol("admin")
    mocked.createSession.mockResolvedValue(sesionAbierta)
    render(<StudyCapturePage />)
    const user = userEvent.setup()
    await user.selectOptions(await screen.findByRole("combobox", { name: /Ejercicio/ }), "1")
    await user.selectOptions(screen.getByRole("combobox", { name: /Participante/ }), "P01")
    await user.click(screen.getByRole("button", { name: "Abrir sesión" }))
    await screen.findByRole("button", { name: "Guardar fichas" })

    await user.click(screen.getByRole("button", { name: "Guardar fichas" }))
    expect(mocked.loadManual).not.toHaveBeenCalled()
    expect(await screen.findByText("Registro E01-R01: indique si fue integrado.")).toBeInTheDocument()
  })

  it("guarda la ficha completa y muestra el error del servidor si la rechaza", async () => {
    comoRol("admin")
    mocked.createSession.mockResolvedValue(sesionAbierta)
    mocked.loadManual.mockRejectedValue({ status: 422, detail: "captura incompleta en tareas" })
    render(<StudyCapturePage />)
    const user = userEvent.setup()
    await user.selectOptions(await screen.findByRole("combobox", { name: /Ejercicio/ }), "1")
    await user.selectOptions(screen.getByRole("combobox", { name: /Participante/ }), "P01")
    await user.click(screen.getByRole("button", { name: "Abrir sesión" }))
    await screen.findByRole("button", { name: "Guardar fichas" })

    await user.type(screen.getByLabelText("Inicio tarea 1"), "2026-12-01T09:00")
    await user.type(screen.getByLabelText("Fin tarea 1"), "2026-12-01T09:05")
    await user.selectOptions(screen.getByLabelText("Correcta tarea 1"), "si")
    await user.selectOptions(screen.getByLabelText("Integrado E01-R01"), "si")
    await user.type(screen.getByLabelText("Minuto E01-I01"), "4")
    await user.click(screen.getByRole("button", { name: "Guardar fichas" }))

    await waitFor(() => expect(mocked.loadManual).toHaveBeenCalledTimes(1))
    expect(mocked.loadManual.mock.calls[0][1].informaciones).toEqual([{ clave: "E01-I01", minuto_disponible: 4 }])
    expect(await screen.findByText("captura incompleta en tareas")).toBeInTheDocument()
  })

  it("tras guardar, los campos muestran lo que quedó en el servidor", async () => {
    comoRol("admin")
    mocked.createSession.mockResolvedValue(sesionAbierta)
    const guardada: StudySessionView = {
      ...sesionAbierta,
      estado: "en_curso",
      tareas: [{ ...sesionAbierta.tareas![0], inicio: "2026-12-01T09:00:00", fin: "2026-12-01T09:01:30",
        duracion_seg: 90, correcta_final: true }],
      registros: [{ ...sesionAbierta.registros![0], integrado_final: false }],
      infos: [{ ...sesionAbierta.infos![0], minuto_disponible: 7, a_tiempo: true, confirmado_por: "admin" }],
    }
    mocked.loadManual.mockResolvedValue(guardada)
    render(<StudyCapturePage />)
    const user = userEvent.setup()
    await user.selectOptions(await screen.findByRole("combobox", { name: /Ejercicio/ }), "1")
    await user.selectOptions(screen.getByRole("combobox", { name: /Participante/ }), "P01")
    await user.click(screen.getByRole("button", { name: "Abrir sesión" }))
    await screen.findByRole("button", { name: "Guardar fichas" })

    await user.type(screen.getByLabelText("Inicio tarea 1"), "2026-12-01T09:00")
    await user.type(screen.getByLabelText("Fin tarea 1"), "2026-12-01T09:01:30")
    await user.selectOptions(screen.getByLabelText("Correcta tarea 1"), "si")
    await user.selectOptions(screen.getByLabelText("Integrado E01-R01"), "no")
    await user.type(screen.getByLabelText("Minuto E01-I01"), "7")
    await user.click(screen.getByRole("button", { name: "Guardar fichas" }))

    await screen.findByText(/Fichas guardadas/)
    expect((screen.getByLabelText("Inicio tarea 1") as HTMLInputElement).value).toBe("2026-12-01T09:00")
    expect((screen.getByLabelText("Correcta tarea 1") as HTMLSelectElement).value).toBe("si")
    expect((screen.getByLabelText("Integrado E01-R01") as HTMLSelectElement).value).toBe("no")
    expect((screen.getByLabelText("Minuto E01-I01") as HTMLInputElement).value).toBe("7")
  })

  it("una sesión cerrada muestra sus fichas de solo lectura", async () => {
    comoRol("admin")
    const cerrada: StudySessionView = {
      ...sesionAbierta,
      estado: "cerrada",
      tareas: [{ ...sesionAbierta.tareas![0], inicio: "2026-12-01T09:00:00", fin: "2026-12-01T09:01:30",
        duracion_seg: 90, correcta_final: true }],
      registros: [{ ...sesionAbierta.registros![0], integrado_final: true }],
      infos: [{ ...sesionAbierta.infos![0], minuto_disponible: null, a_tiempo: false, confirmado_por: "admin" }],
    }
    mocked.createSession.mockResolvedValue(cerrada)
    render(<StudyCapturePage />)
    const user = userEvent.setup()
    await user.selectOptions(await screen.findByRole("combobox", { name: /Ejercicio/ }), "1")
    await user.selectOptions(screen.getByRole("combobox", { name: /Participante/ }), "P01")
    await user.click(screen.getByRole("button", { name: "Abrir sesión" }))

    const vista = await screen.findByLabelText("Fichas guardadas")
    expect(vista).toHaveTextContent("90")
    expect(vista).toHaveTextContent("No disponible")
    expect(screen.queryByRole("button", { name: "Guardar fichas" })).toBeNull()
  })
})
