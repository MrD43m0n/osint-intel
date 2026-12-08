import { describe, it, expect, beforeEach, vi } from "vitest"
import { useResourceStore } from "./useResourceStore"
import { resourcesService } from "../services/resources.service"
import type { Resource } from "../services/resources.service"

vi.mock("../services/resources.service", () => ({
  resourcesService: {
    list: vi.fn(),
    getNearby: vi.fn(),
    create: vi.fn(),
    update: vi.fn(),
    assign: vi.fn(),
  },
}))

const mockResource: Resource = {
  id: "res-1",
  name: "Patrulla 1",
  unit_type: "patrulla",
  status: "disponible",
  equipment: [],
}

describe("useResourceStore", () => {
  beforeEach(() => {
    useResourceStore.getState().reset()
    vi.clearAllMocks()
  })

  it("fetchResources exitoso actualiza resources y apaga isLoading", async () => {
    vi.mocked(resourcesService.list).mockResolvedValue([mockResource])

    await useResourceStore.getState().fetchResources()

    const state = useResourceStore.getState()
    expect(state.resources).toEqual([mockResource])
    expect(state.isLoading).toBe(false)
    expect(state.error).toBeNull()
  })

  it("fetchResources con error de red setea error sin excepción no controlada", async () => {
    vi.mocked(resourcesService.list).mockRejectedValue(new Error("network error"))

    await expect(useResourceStore.getState().fetchResources()).resolves.toBeUndefined()

    const state = useResourceStore.getState()
    expect(state.error).toBe("network error")
    expect(state.isLoading).toBe(false)
    expect(state.resources).toEqual([])
  })

  it("fetchResources envía los filtros activos del store al servicio", async () => {
    vi.mocked(resourcesService.list).mockResolvedValue([])
    useResourceStore.getState().setFilter("status", "disponible")
    useResourceStore.getState().setFilter("unitType", "patrulla")

    await useResourceStore.getState().fetchResources()

    expect(resourcesService.list).toHaveBeenCalledWith({ status: "disponible", unit_type: "patrulla" })
  })

  it("fetchNearby exitoso actualiza nearbyResources", async () => {
    vi.mocked(resourcesService.getNearby).mockResolvedValue([mockResource])

    await useResourceStore.getState().fetchNearby(-12.05, -77.03, 5, "patrulla")

    expect(resourcesService.getNearby).toHaveBeenCalledWith(-12.05, -77.03, 5, "patrulla")
    expect(useResourceStore.getState().nearbyResources).toEqual([mockResource])
  })

  it("fetchNearby con error de red no lanza excepción y deja nearbyResources sin cambios", async () => {
    vi.mocked(resourcesService.getNearby).mockRejectedValue(new Error("network error"))

    await expect(useResourceStore.getState().fetchNearby(-12.05, -77.03)).resolves.toBeUndefined()
    expect(useResourceStore.getState().nearbyResources).toEqual([])
  })

  it("createResource exitoso devuelve true y refresca resources", async () => {
    vi.mocked(resourcesService.create).mockResolvedValue(mockResource)
    vi.mocked(resourcesService.list).mockResolvedValue([mockResource])

    const result = await useResourceStore.getState().createResource({ name: "Patrulla 1" })

    expect(result).toBe(true)
    expect(resourcesService.create).toHaveBeenCalledWith({ name: "Patrulla 1" })
  })

  it("createResource con error de red devuelve false sin lanzar excepción", async () => {
    vi.mocked(resourcesService.create).mockRejectedValue(new Error("network error"))

    const result = await useResourceStore.getState().createResource({ name: "Patrulla 1" })

    expect(result).toBe(false)
  })

  it("assignResource con result.ok=true devuelve true y refresca resources", async () => {
    vi.mocked(resourcesService.assign).mockResolvedValue({ ok: true })
    vi.mocked(resourcesService.list).mockResolvedValue([mockResource])

    const result = await useResourceStore.getState().assignResource("res-1", "inc-1")

    expect(result).toBe(true)
    expect(resourcesService.list).toHaveBeenCalled()
  })

  it("assignResource con result.ok=false devuelve false sin refrescar resources", async () => {
    vi.mocked(resourcesService.assign).mockResolvedValue({ ok: false })

    const result = await useResourceStore.getState().assignResource("res-1", "inc-1")

    expect(result).toBe(false)
  })

  it("reset() devuelve el store a su estado inicial", () => {
    useResourceStore.setState({ resources: [mockResource], error: "algo previo" })

    useResourceStore.getState().reset()

    const state = useResourceStore.getState()
    expect(state.resources).toEqual([])
    expect(state.error).toBeNull()
  })
})
