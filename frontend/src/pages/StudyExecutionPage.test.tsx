import { describe, it, expect, beforeEach, vi } from "vitest"
import { render, screen, waitFor, within } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import { StudyExecutionPage } from "./StudyExecutionPage"
import { studyService } from "../services/study.service"
import type { StudySessionView } from "../services/study.service"
import { useAuthStore } from "../store/useAuthStore"

vi.mock("../services/study.service", () => ({
  studyService: {
    status: vi.fn(), listSessions: vi.fn(), templates: vi.fn(), participants: vi.fn(), createSession: vi.fn(),
    getSession: vi.fn(), start: vi.fn(), close: vi.fn(), voidSession: vi.fn(), createParticipant: vi.fn(),
    linkParticipant: vi.fn(), overrideTarea: vi.fn(), overrideRegistro: vi.fn(), overrideInfo: vi.fn(),
  },
}))
const mocked = vi.mocked(studyService)

const TAREAS = [
  { id: 11, orden: 1, tipo: "registro", perfil: "operador", instruccion: "Registrar", modulo: "sutran", accion: "importar_fuente",
    estado: "completada", inicio: "2026-12-01T09:00:10", fin: "2026-12-01T09:01:40", duracion_seg: 90, correcta_final: true, evaluacion_auto: "correcta" },
  { id: 12, orden: 2, tipo: "consulta", perfil: "operador", instruccion: "Consultar", modulo: "cop", accion: "consulta",
    estado: "pendiente", inicio: null, fin: null, duracion_seg: null, correcta_final: null },
]

function sesion(cambios: Partial<StudySessionView> = {}): StudySessionView {
  return {
    id: 5, codigo: "E01", template_id: 1, version: 3, fase: "postest", participante_codigo: "P02", titulo: "Huaico",
    oficial_codigo: null, observador: "admin", modo_captura: "sistema", estado: "en_curso", integrada: true,
    demo: false, region: "EST-S005", inicio: "2026-12-01T09:00:00", fin: null, ahora: "2026-12-01T09:02:00",
    contadores: {
      total_tareas: 2, tarea_actual: 2, en_curso: false, completadas: 1, incompletas: 0,
      correctas: 1, incorrectas: 0, informaciones_total: 1, informaciones_verificadas: 0,
    },
    tareas: TAREAS,
    registros: [{ id: 21, clave: "E01-R01", descripcion: "Vía", fuente_origen: "E01-S01", integrado_final: null }],
    infos: [{ id: 31, clave: "E01-I01", descripcion: "Ubicación", plazo_min: 10, minuto_disponible: null, a_tiempo: null, confirmado_por: null }],
    ...cambios,
  }
}
const plantilla = (id: number, codigo: string, estado: string, integrada = true) => ({
  id, codigo, version: 1, titulo: `Título ${codigo}`, estado, integrada, n_tareas: 6, n_registros: 4, n_informaciones: 3 }) as never
const comoRol = (role: string) => useAuthStore.setState({ user: { id: 1, username: "obs", email: "", role } as never })

beforeEach(() => {
  vi.clearAllMocks()
  comoRol("admin")
  mocked.status.mockResolvedValue({ enabled: true, version: "1.0.0" })
  mocked.listSessions.mockResolvedValue([sesion({ tareas: [], registros: [], infos: [] })])
  mocked.templates.mockResolvedValue([plantilla(1, "E01", "congelado"), plantilla(2, "E02", "borrador"), plantilla(3, "E09", "congelado", false)])
  mocked.participants.mockResolvedValue([
    { codigo: "P02", perfil: "operador", grado: null, activo: true, usuario: "op2" },
    { codigo: "P03", perfil: "operador", grado: null, activo: true, usuario: null },
  ])
  mocked.getSession.mockResolvedValue(sesion())
})

async function abrir(s: StudySessionView = sesion()) {
  mocked.getSession.mockResolvedValue(s)
  render(<StudyExecutionPage />)
  await userEvent.click(await screen.findByRole("button", { name: "Abrir" }))
  await screen.findByRole("heading", { name: /E01 v3/ })
}

describe("StudyExecutionPage", () => {
  it("al analista le indica que use el panel flotante y al viewer no le da acceso", async () => {
    comoRol("analyst")
    const { unmount } = render(<StudyExecutionPage />)
    expect(await screen.findByText(/panel\s+flotante/)).toBeInTheDocument()
    expect(mocked.listSessions).not.toHaveBeenCalled()
    unmount()
    comoRol("viewer")
    render(<StudyExecutionPage />)
    expect(await screen.findByText(/Solo el personal de análisis/)).toBeInTheDocument()
  })

  it("solo ofrece ejercicios congelados de la plataforma; los borradores, únicamente en demostración", async () => {
    render(<StudyExecutionPage />)
    await screen.findByRole("option", { name: /E01 v1/ })
    expect(screen.queryByRole("option", { name: /E02/ })).toBeNull()
    expect(screen.queryByRole("option", { name: /E09/ })).toBeNull()
    await userEvent.click(screen.getByLabelText(/Ejercicio de demostración/))
    expect(screen.getByRole("option", { name: /E02 v1.*borrador/ })).toBeInTheDocument()
  })

  it("no deja elegir a un participante sin usuario y crea el ejercicio con los datos elegidos", async () => {
    mocked.createSession.mockResolvedValue(sesion({ estado: "preparada", inicio: null }))
    render(<StudyExecutionPage />)
    expect(await screen.findByRole("option", { name: /P03 · sin usuario/ })).toBeDisabled()
    await userEvent.selectOptions(screen.getByLabelText("Ejercicio"), "1")
    await userEvent.selectOptions(screen.getByLabelText("Participante (operador)"), "P02")
    await userEvent.click(screen.getByRole("button", { name: "Crear ejercicio" }))
    expect(mocked.createSession).toHaveBeenCalledWith(expect.objectContaining({
      template_id: 1, participante_codigo: "P02", fase: "postest", modo_captura: "sistema", demo: false }))
    expect(await screen.findByRole("button", { name: "Iniciar ejercicio" })).toBeInTheDocument()
  })

  it("registra participantes nuevos y vincula los existentes a su usuario", async () => {
    mocked.createParticipant.mockResolvedValue({} as never)
    mocked.linkParticipant.mockResolvedValue({} as never)
    render(<StudyExecutionPage />)
    const zona = within(await screen.findByRole("region", { name: "Participantes" }))
    await zona.findByText(/P03 · operador · sin usuario/)
    await userEvent.selectOptions(zona.getByLabelText("Código"), "P03")
    await userEvent.type(zona.getByLabelText("Usuario de la plataforma"), "op3")
    await userEvent.click(zona.getByRole("button", { name: "Vincular usuario" }))
    await waitFor(() => expect(mocked.linkParticipant).toHaveBeenCalledWith("P03", "op3"))
    await userEvent.selectOptions(zona.getByLabelText("Código"), "P04")
    await userEvent.type(zona.getByLabelText("Usuario de la plataforma"), "op4")
    await userEvent.click(zona.getByRole("button", { name: "Registrar" }))
    await waitFor(() => expect(mocked.createParticipant).toHaveBeenCalledWith({ codigo: "P04", perfil: "operador", usuario: "op4" }))
  })

  it("muestra el avance sin pedir IDs ni ofrecer hacer las tareas, y no cierra con tareas pendientes", async () => {
    await abrir()
    expect(screen.getByText(/Terminadas: 1 de 2/)).toBeInTheDocument()
    expect(screen.getByText("duró 01:30")).toBeInTheDocument()
    expect(screen.queryByLabelText(/artefactos/i)).toBeNull()
    expect(screen.queryByRole("button", { name: "Iniciar tarea" })).toBeNull()
    expect(screen.getByRole("button", { name: "Cerrar ejercicio" })).toBeDisabled()
  })

  it("cierra cuando todo terminó y muestra F-02 y F-03 calculadas por el sistema", async () => {
    const contadores = { ...sesion().contadores!, completadas: 2 }
    mocked.close.mockResolvedValue(sesion({
      estado: "cerrada", contadores, fin: "2026-12-01T09:10:00",
      registros: [{ ...sesion().registros![0], integrado_final: true }],
      infos: [{ ...sesion().infos![0], minuto_disponible: 1.7, a_tiempo: true, confirmado_por: "sistema" }],
    }))
    await abrir(sesion({ contadores }))
    await userEvent.click(screen.getByRole("button", { name: "Cerrar ejercicio" }))
    expect(await screen.findByText(/disponible al minuto 1.7/)).toBeInTheDocument()
    expect(screen.getByText("✅ integrado")).toBeInTheDocument()
    expect(screen.queryByRole("button", { name: "Cerrar ejercicio" })).toBeNull()
  })

  it.each([
    ["tarea 1", "overrideTarea", [5, 11, { correcta_final: false, motivo: "Motivo real" }]],
    ["E01-R01", "overrideRegistro", [5, 21, { integrado_final: false, motivo: "Motivo real" }]],
    ["E01-I01", "overrideInfo", [5, 31, { a_tiempo: false, motivo: "Motivo real" }]],
  ] as const)("corrige %s solo con motivo", async (etiqueta, metodo, esperado) => {
    const cerrada = sesion({
      estado: "cerrada",
      registros: [{ ...sesion().registros![0], integrado_final: true }],
      infos: [{ ...sesion().infos![0], minuto_disponible: 2, a_tiempo: true }],
    })
    mocked[metodo].mockResolvedValue(cerrada)
    await abrir(cerrada)
    const valor = screen.getByLabelText(`Valor corregido de ${etiqueta}`)
    const guardar = within(valor.parentElement!).getByRole("button", { name: "Guardar corrección", hidden: true })
    expect(guardar).toBeDisabled()
    await userEvent.click(screen.getByText(`Corregir ${etiqueta}`))
    await userEvent.selectOptions(valor, "no")
    await userEvent.type(screen.getByLabelText(`Motivo de la corrección de ${etiqueta}`), "Motivo real")
    await userEvent.click(guardar)
    expect(mocked[metodo]).toHaveBeenCalledWith(...esperado)
  })

  it("avisa si alguna acción no se pudo registrar y permite anular con motivo", async () => {
    mocked.voidSession.mockResolvedValue(sesion({ estado: "anulada" }))
    await abrir(sesion({ captura_fallida: true }))
    expect(screen.getByRole("alert")).toHaveTextContent(/no se pudo registrar/)
    await userEvent.click(screen.getByText("Anular el ejercicio"))
    const boton = screen.getByRole("button", { name: "Anular ejercicio" })
    expect(boton).toBeDisabled()
    await userEvent.type(screen.getByLabelText("Motivo de la anulación"), "corte de luz")
    await userEvent.click(boton)
    expect(mocked.voidSession).toHaveBeenCalledWith(5, "corte de luz")
  })
})
