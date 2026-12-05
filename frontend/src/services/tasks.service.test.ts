import { describe, it, expect, vi, beforeEach } from "vitest"
import { tasksService } from "./tasks.service"
import { api } from "../utils/api"

vi.mock("../utils/api", () => ({
  api: {
    get: vi.fn(),
    post: vi.fn(),
    patch: vi.fn(),
  },
}))

describe("tasksService", () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it("list() sin parámetros llama GET /c2/tasks sin query string", () => {
    tasksService.list()
    expect(api.get).toHaveBeenCalledWith("/c2/tasks")
  })

  it("list() con parámetros arma la query string correctamente", () => {
    tasksService.list({ incident_id: "inc-1", status: "pendiente", priority: "alta" })
    expect(api.get).toHaveBeenCalledWith(
      "/c2/tasks?incident_id=inc-1&status=pendiente&priority=alta"
    )
  })

  it("create() arma la query string con los campos obligatorios", () => {
    tasksService.create({ incident_id: "inc-1", title: "Verificar zona", priority: "alta" })
    expect(api.post).toHaveBeenCalledWith(
      "/c2/tasks?incident_id=inc-1&title=Verificar+zona&priority=alta"
    )
  })

  it("create() incluye description y assigned_to cuando se proveen", () => {
    tasksService.create({
      incident_id: "inc-1",
      title: "Verificar zona",
      priority: "alta",
      description: "Revisar reportes",
      assigned_to: "analista1",
    })
    const calledUrl = vi.mocked(api.post).mock.calls[0][0] as string
    expect(calledUrl).toContain("incident_id=inc-1")
    expect(calledUrl).toContain("title=Verificar+zona")
    expect(calledUrl).toContain("priority=alta")
    expect(calledUrl).toContain("description=Revisar+reportes")
    expect(calledUrl).toContain("assigned_to=analista1")
  })

  it("update() llama PATCH con status y assigned_to cuando se proveen", () => {
    tasksService.update("task-1", "completada", "analista2")
    expect(api.patch).toHaveBeenCalledWith(
      "/c2/tasks/task-1?status=completada&assigned_to=analista2"
    )
  })

  it("update() sin parámetros opcionales llama PATCH sin query string", () => {
    tasksService.update("task-1")
    expect(api.patch).toHaveBeenCalledWith("/c2/tasks/task-1?")
  })

  it("complete() llama POST /c2/tasks/:id/complete", () => {
    tasksService.complete("task-1")
    expect(api.post).toHaveBeenCalledWith("/c2/tasks/task-1/complete")
  })
})
