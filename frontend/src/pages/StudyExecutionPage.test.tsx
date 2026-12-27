import { describe, it, expect, beforeEach, vi } from "vitest"
import { render, screen, waitFor } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import { StudyExecutionPage } from "./StudyExecutionPage"
import { studyService } from "../services/study.service"
import { c2Service } from "../services/c2.service"
import type { StudySessionView } from "../services/study.service"
import { useAuthStore } from "../store/useAuthStore"

vi.mock("../services/c2.service", () => ({
  c2Service: { listIncidents: vi.fn() },
}))

vi.mock("../services/study.service", () => ({
  studyService: {
    status: vi.fn(),
    listSessions: vi.fn(),
    templates: vi.fn(),
    participants: vi.fn(),
    createSession: vi.fn(),
    getSession: vi.fn(),
    start: vi.fn(),
    startTask: vi.fn(),
    finishTask: vi.fn(),
    infoAvailable: vi.fn(),
    infoUnavailable: vi.fn(),
    close: vi.fn(),
    participantSummary: vi.fn(),
    overrideTarea: vi.fn(),
    overrideRegistro: vi.fn(),
  },
}))

const mocked = vi.mocked(studyService)

function sesion(sobrescribir: Partial<StudySessionView> = {}): StudySessionView {
  return {
    id: 5, codigo: "E01", template_id: 1, version: 1, fase: "postest", participante_codigo: "P02",
    oficial_codigo: null, observador: "admin", modo_captura: "sistema", estado: "en_curso",
    demo: false, region: "EST-S005", inicio: "2026-12-01T09:00:00", fin: null,
    ahora: new Date().toISOString().slice(0, 23),
    contadores: {
      total_tareas: 2, tarea_actual: 1, en_curso: false, completadas: 0, incompletas: 0,
      correctas: 0, incorrectas: 0, informaciones_total: 1, informaciones_verificadas: 0,
    },
    tareas: [
      { id: 11, orden: 1, tipo: "registro", perfil: "operador", instruccion: "Registrar", estado: "pendiente",
        inicio: null, fin: null, duracion_seg: null, correcta_final: null },
      { id: 12, orden: 2, tipo: "consulta", perfil: "operador", instruccion: "Consultar", estado: "pendiente",
        inicio: null, fin: null, duracion_seg: null, correcta_final: null },
    ],
    registros: [{ id: 21, clave: "E01-R01", descripcion: "Deslizamiento", fuente_origen: "E01-S01", integrado_final: null }],
    infos: [{ id: 31, clave: "E01-I01", descripcion: "Ubicación", plazo_min: 10, minuto_disponible: null,
      a_tiempo: null, confirmado_por: null }],
    ...sobrescribir,
  }
}

function comoRol(role: string) {
  useAuthStore.setState({ user: { id: 1, username: "obs", email: "", role } as never })
}

beforeEach(() => {
  vi.clearAllMocks()
  mocked.status.mockResolvedValue({ enabled: true, version: "1.0.0" })
  mocked.listSessions.mockResolvedValue([sesion({ tareas: [], registros: [], infos: [] })])
  mocked.templates.mockResolvedValue([])
  vi.mocked(c2Service.listIncidents).mockResolvedValue({ incidents: [], total: 0, page: 1, page_size: 200 } as never)
  mocked.participants.mockResolvedValue([])
  mocked.participantSummary.mockResolvedValue({
    participante_codigo: "P02", fase: "postest", ejercicios_cerrados: 0, ejercicios_total: 20, tareas_finalizadas: 0,
  })
})

async function abrirPrimeraSesion(user: ReturnType<typeof userEvent.setup>) {
  mocked.getSession.mockResolvedValue(sesion())
  await user.click(await screen.findByRole("button", { name: "Abrir" }))
  await screen.findByText(/Tarea 1 de 2/)
}

describe("StudyExecutionPage", () => {
  it("el viewer no ejecuta ejercicios", async () => {
    comoRol("viewer")
    render(<StudyExecutionPage />)
    expect(await screen.findByText(/Solo el personal de análisis/)).toBeInTheDocument()
  })

  it("el analista abre un ejercicio y ve contadores y tareas", async () => {
    comoRol("analyst")
    render(<StudyExecutionPage />)
    const user = userEvent.setup()
    await abrirPrimeraSesion(user)
    expect(screen.getByText(/Completadas: 0/)).toBeInTheDocument()
    expect(screen.getAllByRole("button", { name: "Iniciar tarea" })).toHaveLength(2)
  })

  it("iniciar una tarea llama al servidor con su id", async () => {
    comoRol("analyst")
    mocked.startTask.mockResolvedValue(sesion({
      tareas: [{ ...sesion().tareas![0], estado: "en_curso", inicio: "2026-12-01T09:00:00" }, sesion().tareas![1]],
      contadores: { ...sesion().contadores!, en_curso: true },
    }))
    render(<StudyExecutionPage />)
    const user = userEvent.setup()
    await abrirPrimeraSesion(user)
    await user.click(screen.getAllByRole("button", { name: "Iniciar tarea" })[0])
    await waitFor(() => expect(mocked.startTask).toHaveBeenCalledWith(5, 11))
    expect(await screen.findByRole("button", { name: "Finalizar tarea" })).toBeInTheDocument()
  })

  it("una tarea incompleta sin motivo no se envía", async () => {
    comoRol("analyst")
    mocked.getSession.mockResolvedValue(sesion({
      tareas: [{ ...sesion().tareas![0], estado: "en_curso", inicio: "2026-12-01T09:00:00" }, sesion().tareas![1]],
      contadores: { ...sesion().contadores!, en_curso: true },
    }))
    render(<StudyExecutionPage />)
    const user = userEvent.setup()
    await user.click(await screen.findByRole("button", { name: "Abrir" }))
    await screen.findByText(/Tarea 1 de 2/)

    await user.click(screen.getByLabelText("Incompleta"))
    await user.click(screen.getByRole("button", { name: "Finalizar tarea" }))
    expect(mocked.finishTask).not.toHaveBeenCalled()
    expect(await screen.findByText(/motivo de al menos 5 caracteres/)).toBeInTheDocument()
  })

  it("solo el observador puede cerrar, y solo cuando todas las tareas están finalizadas", async () => {
    comoRol("analyst")
    mocked.getSession.mockResolvedValue(sesion({
      tareas: [
        { ...sesion().tareas![0], estado: "completada", correcta_final: true, duracion_seg: 90 },
        { ...sesion().tareas![1], estado: "completada", correcta_final: false, duracion_seg: 60 },
      ],
      contadores: { ...sesion().contadores!, completadas: 2, correctas: 1, incorrectas: 1, tarea_actual: null },
    }))
    render(<StudyExecutionPage />)
    const user = userEvent.setup()
    await user.click(await screen.findByRole("button", { name: "Abrir" }))
    await screen.findByText(/Completadas: 2/)
    expect(screen.getByRole("button", { name: "Cerrar ejercicio" })).toBeDisabled()
    expect(screen.getByText(/Solo el observador cierra/)).toBeInTheDocument()
  })

  it("la información disponible se registra con el oficial", async () => {
    comoRol("admin")
    mocked.getSession.mockResolvedValue(sesion())
    mocked.infoAvailable.mockResolvedValue(sesion({
      infos: [{ id: 31, clave: "E01-I01", descripcion: "Ubicación", plazo_min: 10, minuto_disponible: 4,
        a_tiempo: true, confirmado_por: "admin" }],
    }))
    render(<StudyExecutionPage />)
    const user = userEvent.setup()
    await user.click(await screen.findByRole("button", { name: "Abrir" }))
    await screen.findByText(/Tarea 1 de 2/)
    await user.click(screen.getByRole("button", { name: "Información disponible" }))
    await waitFor(() => expect(mocked.infoAvailable).toHaveBeenCalledWith(5, 31))
    expect(await screen.findByText(/a tiempo/)).toBeInTheDocument()
  })

  it("el observador corrige una tarea finalizada, con motivo obligatorio", async () => {
    comoRol("admin")
    const finalizada = sesion({
      estado: "en_curso",
      tareas: [
        { ...sesion().tareas![0], estado: "completada", correcta_final: true, duracion_seg: 90, evaluacion_auto: "correcta" },
        sesion().tareas![1],
      ],
      contadores: { ...sesion().contadores!, completadas: 1, correctas: 1, tarea_actual: 2 },
    })
    mocked.getSession.mockResolvedValue(finalizada)
    mocked.overrideTarea.mockResolvedValue({ ...finalizada, tareas: [{ ...finalizada.tareas![0], correcta_final: false }, finalizada.tareas![1]] })
    render(<StudyExecutionPage />)
    const user = userEvent.setup()
    await user.click(await screen.findByRole("button", { name: "Abrir" }))
    await screen.findByText(/Tarea 2 de 2/)

    const guardar = screen.getByRole("button", { name: "Guardar corrección" })
    expect(guardar).toBeDisabled()
    await user.selectOptions(screen.getByLabelText("Corregir tarea 1"), "no")
    await user.type(screen.getByLabelText("Motivo corrección tarea 1"), "Fue incorrecta")
    expect(guardar).toBeEnabled()
    await user.click(guardar)
    await waitFor(() => expect(mocked.overrideTarea).toHaveBeenCalledWith(5, 11, { correcta_final: false, motivo: "Fue incorrecta" }))
  })

  it("el analista no ve los controles de corrección", async () => {
    comoRol("analyst")
    mocked.getSession.mockResolvedValue(sesion({
      tareas: [{ ...sesion().tareas![0], estado: "completada", correcta_final: true, duracion_seg: 90 }, sesion().tareas![1]],
    }))
    render(<StudyExecutionPage />)
    const user = userEvent.setup()
    await user.click(await screen.findByRole("button", { name: "Abrir" }))
    await screen.findByText(/Tarea 1 de 2/)
    expect(screen.queryByRole("button", { name: "Guardar corrección" })).toBeNull()
  })

  it("lista los incidentes creados por el usuario en la tarea y declara su ID como artefacto", async () => {
    comoRol("analyst")
    const inicioTarea = new Date().toISOString().slice(0, 23)
    mocked.getSession.mockResolvedValue(sesion({
      tareas: [
        { id: 11, orden: 1, tipo: "registro", perfil: "operador", instruccion: "Registrar", estado: "en_curso",
          inicio: inicioTarea, fin: null, duracion_seg: null, correcta_final: null },
        { id: 12, orden: 2, tipo: "consulta", perfil: "operador", instruccion: "Consultar", estado: "pendiente",
          inicio: null, fin: null, duracion_seg: null, correcta_final: null },
      ],
    }))
    const ahora = new Date().toISOString().slice(0, 23)
    vi.mocked(c2Service.listIncidents).mockResolvedValue({
      total: 3, page: 1, page_size: 200,
      incidents: [
        { id: "11111111-2222-3333-4444-555555555555", title: "Deslizamiento Carretera Central", incident_type: "deslizamiento",
          severity: "medio", region: "Lima", created_by: "obs", created_at: ahora },
        { id: "99999999-0000-0000-0000-000000000000", title: "Incidente de otro usuario", incident_type: "incendio",
          severity: "critico", region: "Lima", created_by: "otro", created_at: ahora },
        { id: "88888888-0000-0000-0000-000000000000", title: "Incidente anterior a la tarea", incident_type: "via_cerrada",
          severity: "medio", region: "Lima", created_by: "obs", created_at: "2020-01-01T00:00:00" },
      ],
    } as never)
    render(<StudyExecutionPage />)
    const user = userEvent.setup()
    await user.click(await screen.findByRole("button", { name: "Abrir" }))
    await screen.findByText(/Tarea 1 de 2/)

    expect(await screen.findByText("Deslizamiento Carretera Central")).toBeInTheDocument()
    expect(screen.queryByText("Incidente de otro usuario")).toBeNull()
    expect(screen.queryByText("Incidente anterior a la tarea")).toBeNull()

    await user.click(screen.getByRole("button", { name: "Usar ID en la tarea" }))
    expect(screen.getByRole("textbox", { name: "IDs de artefactos" })).toHaveValue("11111111-2222-3333-4444-555555555555")
  })
})
