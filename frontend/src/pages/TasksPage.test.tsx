import { describe, it, expect, beforeEach, vi } from "vitest"
import { render, screen, waitFor } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import { TasksPage } from "./TasksPage"
import { tasksService } from "../services/tasks.service"
import { resourcesService } from "../services/resources.service"
import { c2Service } from "../services/c2.service"

vi.mock("../services/c2.service", () => ({ c2Service: { listIncidents: vi.fn() } }))

vi.mock("../services/tasks.service", () => ({
  tasksService: {
    list: vi.fn(),
    create: vi.fn(),
    update: vi.fn(),
    complete: vi.fn(),
  },
}))

vi.mock("../services/resources.service", () => ({
  resourcesService: {
    list: vi.fn(),
  },
}))

const sampleTasks = [
  {
    id: "task-1",
    incident_id: "inc-1",
    title: "Patrullar perímetro",
    description: "Revisar zona afectada",
    priority: "alta",
    status: "pendiente",
    assigned_to: "ALFA-1",
    created_by: "admin",
    created_at: "2026-01-01T10:00:00Z",
  },
  {
    id: "task-2",
    incident_id: "inc-2",
    title: "Tarea completada",
    priority: "baja",
    status: "completada",
    created_at: "2026-01-02T10:00:00Z",
  },
]

const sampleAvailableResources = [
  { id: "res-1", name: "Patrulla Alfa", unit_type: "patrulla", call_sign: "ALFA-1", status: "disponible", equipment: [] },
]

describe("TasksPage", () => {
  beforeEach(() => {
    vi.clearAllMocks()
    vi.mocked(tasksService.list).mockResolvedValue([])
    vi.mocked(resourcesService.list).mockResolvedValue([])
    vi.mocked(c2Service.listIncidents).mockResolvedValue({ incidents: [], total: 0, page: 1, page_size: 50 } as never)
  })

  it("permite vincular la tarea a un incidente activo y, sin elegir, conserva el código propio", async () => {
    vi.mocked(c2Service.listIncidents).mockResolvedValue({
      incidents: [{ id: "inc-9", title: "Huaico en Chosica", status: "nuevo" }, { id: "inc-0", title: "Cerrado", status: "cerrado" }],
      total: 2, page: 1, page_size: 50,
    } as never)
    vi.mocked(tasksService.create).mockResolvedValue({} as never)
    const user = userEvent.setup()
    render(<TasksPage />)
    await user.click(screen.getByRole("button", { name: /Nueva Tarea/ }))
    const selector = screen.getByLabelText("Vincular a un incidente")
    await screen.findByRole("option", { name: "Huaico en Chosica" })
    expect(screen.queryByRole("option", { name: "Cerrado" })).toBeNull()
    const codigo = (screen.getByLabelText("ID del incidente") as HTMLInputElement).value
    expect(codigo).toMatch(/^T1-\d{6}$/)

    await user.selectOptions(selector, "inc-9")
    await user.selectOptions(selector, "")
    expect(screen.getByLabelText("ID del incidente")).toHaveValue(codigo)
    await user.selectOptions(selector, "inc-9")
    await user.type(screen.getByLabelText("Título de la tarea"), "Evacuar")
    await user.click(screen.getByRole("button", { name: "Crear Tarea" }))
    await waitFor(() => expect(tasksService.create).toHaveBeenCalledWith(expect.objectContaining({ incident_id: "inc-9" })))
  })

  it("al montar llama a tasksService.list y renderiza las tareas obtenidas", async () => {
    vi.mocked(tasksService.list).mockResolvedValue(sampleTasks as never)

    render(<TasksPage />)

    await waitFor(() => expect(screen.getByText("Patrullar perímetro")).toBeInTheDocument())
    expect(screen.getByText("Tarea completada")).toBeInTheDocument()
    expect(screen.getByText("2 tareas")).toBeInTheDocument()
    expect(tasksService.list).toHaveBeenCalledWith({ status: undefined, priority: undefined })
  })

  it("muestra el mensaje de 'sin tareas' cuando la lista está vacía", async () => {
    render(<TasksPage />)
    await waitFor(() => expect(screen.getByText("No hay tareas registradas")).toBeInTheDocument())
  })

  it("muestra el mensaje de error cuando tasksService.list falla", async () => {
    vi.mocked(tasksService.list).mockRejectedValue({ detail: "Error del backend" })

    render(<TasksPage />)

    await waitFor(() => expect(screen.getByText("Error del backend")).toBeInTheDocument())
  })

  it("al cambiar el filtro de estado vuelve a llamar a tasksService.list con el filtro aplicado", async () => {
    render(<TasksPage />)
    await waitFor(() => expect(tasksService.list).toHaveBeenCalledTimes(1))

    const user = userEvent.setup()
    await user.selectOptions(screen.getByLabelText("Filtrar por estado"), "pendiente")

    await waitFor(() =>
      expect(tasksService.list).toHaveBeenLastCalledWith({ status: "pendiente", priority: undefined })
    )
  })

  it("al cambiar el filtro de prioridad vuelve a llamar a tasksService.list con el filtro aplicado", async () => {
    render(<TasksPage />)
    await waitFor(() => expect(tasksService.list).toHaveBeenCalledTimes(1))

    const user = userEvent.setup()
    await user.selectOptions(screen.getByLabelText("Filtrar por prioridad"), "alta")

    await waitFor(() =>
      expect(tasksService.list).toHaveBeenLastCalledWith({ status: undefined, priority: "alta" })
    )
  })

  it("al completar una tarea pendiente llama a tasksService.complete y refresca la lista", async () => {
    vi.mocked(tasksService.list).mockResolvedValue(sampleTasks as never)
    vi.mocked(tasksService.complete).mockResolvedValue({ ok: true, id: "task-1" })

    const user = userEvent.setup()
    render(<TasksPage />)

    await waitFor(() => expect(screen.getByText("Patrullar perímetro")).toBeInTheDocument())
    await user.click(screen.getAllByText("Completar")[0])

    await waitFor(() => expect(tasksService.complete).toHaveBeenCalledWith("task-1"))
    await waitFor(() => expect(tasksService.list).toHaveBeenCalledTimes(2))
  })

  it("al cancelar una tarea pendiente llama a tasksService.update con 'cancelada' y refresca la lista", async () => {
    vi.mocked(tasksService.list).mockResolvedValue(sampleTasks as never)
    vi.mocked(tasksService.update).mockResolvedValue({ ok: true, id: "task-1" })

    const user = userEvent.setup()
    render(<TasksPage />)

    await waitFor(() => expect(screen.getByText("Patrullar perímetro")).toBeInTheDocument())
    await user.click(screen.getAllByText("Cancelar")[0])

    await waitFor(() => expect(tasksService.update).toHaveBeenCalledWith("task-1", "cancelada"))
  })

  it("no muestra botones de Completar/Cancelar para tareas ya completadas", async () => {
    vi.mocked(tasksService.list).mockResolvedValue([sampleTasks[1]] as never)

    render(<TasksPage />)

    await waitFor(() => expect(screen.getByText("Tarea completada")).toBeInTheDocument())
    expect(screen.queryByText("Completar")).not.toBeInTheDocument()
    expect(screen.queryByText("Cancelar")).not.toBeInTheDocument()
  })

  it("al abrir el formulario de creación carga los recursos disponibles y genera un ID de incidente", async () => {
    vi.mocked(resourcesService.list).mockResolvedValue(sampleAvailableResources as never)

    const user = userEvent.setup()
    render(<TasksPage />)
    await waitFor(() => expect(tasksService.list).toHaveBeenCalledTimes(1))

    await user.click(screen.getByRole("button", { name: /Nueva Tarea/i }))

    await waitFor(() => expect(resourcesService.list).toHaveBeenCalledWith({ status: "disponible" }))
    const now = new Date()
    const dd = String(now.getDate()).padStart(2, "0")
    const mm = String(now.getMonth() + 1).padStart(2, "0")
    const yy = String(now.getFullYear()).slice(-2)
    expect(screen.getByLabelText("ID del incidente")).toHaveValue(`T1-${dd}${mm}${yy}`)
    expect(screen.getByText(/ALFA-1 · Patrulla Alfa/)).toBeInTheDocument()
  })

  it("muestra una advertencia cuando no hay recursos disponibles al crear una tarea", async () => {
    const user = userEvent.setup()
    render(<TasksPage />)
    await waitFor(() => expect(tasksService.list).toHaveBeenCalledTimes(1))

    await user.click(screen.getByRole("button", { name: /Nueva Tarea/i }))

    await waitFor(() => expect(screen.getByText("No hay recursos disponibles")).toBeInTheDocument())
  })

  it("al enviar el formulario crea una tarea, la cierra y refresca la lista", async () => {
    vi.mocked(tasksService.create).mockResolvedValue({ ok: true, id: "task-3" })

    const user = userEvent.setup()
    render(<TasksPage />)
    await waitFor(() => expect(tasksService.list).toHaveBeenCalledTimes(1))

    await user.click(screen.getByRole("button", { name: /Nueva Tarea/i }))
    await user.type(screen.getByLabelText("Título de la tarea"), "Revisar zona")
    await user.click(screen.getByRole("button", { name: "Crear Tarea" }))

    await waitFor(() =>
      expect(tasksService.create).toHaveBeenCalledWith(
        expect.objectContaining({ title: "Revisar zona", priority: "media" })
      )
    )
    expect(screen.queryByLabelText("Título de la tarea")).not.toBeInTheDocument()
    await waitFor(() => expect(tasksService.list).toHaveBeenCalledTimes(2))
  })

  it("muestra el error de creación cuando tasksService.create falla y mantiene el formulario abierto", async () => {
    vi.mocked(tasksService.create).mockRejectedValue({ detail: "Título requerido" })

    const user = userEvent.setup()
    render(<TasksPage />)
    await waitFor(() => expect(tasksService.list).toHaveBeenCalledTimes(1))

    await user.click(screen.getByRole("button", { name: /Nueva Tarea/i }))
    await user.type(screen.getByLabelText("Título de la tarea"), "x")
    await user.click(screen.getByRole("button", { name: "Crear Tarea" }))

    await waitFor(() => expect(screen.getByText("Título requerido")).toBeInTheDocument())
    expect(screen.getByLabelText("Título de la tarea")).toBeInTheDocument()
  })
})
