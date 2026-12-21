import { describe, it, expect, beforeEach, vi } from "vitest"
import { useAuthStore } from "./useAuthStore"

// logout() dispara imports dinámicos de estos stores para resetearlos.
// Se mockean para que la resolución sea instantánea y no deje promesas
// pendientes que intenten cargar módulos reales tras terminar el test.
vi.mock("./useCopStore", () => ({ useCopStore: { getState: () => ({ reset: vi.fn() }) } }))
vi.mock("./useRiskStore", () => ({ useRiskStore: { getState: () => ({ reset: vi.fn() }) } }))
vi.mock("./useSitrepStore", () => ({ useSitrepStore: { getState: () => ({ reset: vi.fn() }) } }))
vi.mock("./useResourceStore", () => ({ useResourceStore: { getState: () => ({ reset: vi.fn() }) } }))

const initialState = {
  user: null,
  token: null,
  refreshToken: null,
  isLoading: false,
  error: null,
}

describe("useAuthStore", () => {
  beforeEach(() => {
    useAuthStore.setState({ ...initialState })
    localStorage.clear()
    vi.restoreAllMocks()
  })

  it("login exitoso actualiza el estado con usuario y tokens", async () => {
    const mockUser = { id: 1, username: "admin", email: "admin@osint.local", role: "admin", is_active: true }
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: true,
        json: async () => ({ access_token: "access-123", refresh_token: "refresh-456", user: mockUser }),
      }),
    )

    await useAuthStore.getState().login("admin", "secret")

    const state = useAuthStore.getState()
    expect(state.token).toBe("access-123")
    expect(state.refreshToken).toBe("refresh-456")
    expect(state.user).toEqual(mockUser)
    expect(state.isLoading).toBe(false)
    expect(state.error).toBeNull()
  })

  it("login fallido deja error seteado y relanza la excepción", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: false,
        status: 401,
        json: async () => ({ detail: "Credenciales inválidas" }),
      }),
    )

    await expect(useAuthStore.getState().login("admin", "bad-pass")).rejects.toThrow("Credenciales inválidas")

    const state = useAuthStore.getState()
    expect(state.error).toBe("Credenciales inválidas")
    expect(state.token).toBeNull()
    expect(state.isLoading).toBe(false)
  })

  it("logout limpia usuario y tokens del estado", async () => {
    useAuthStore.setState({
      user: { id: 1, username: "admin", email: "admin@osint.local", role: "admin", is_active: true },
      token: "some-token",
      refreshToken: "some-refresh",
      error: "algo previo",
    })

    useAuthStore.getState().logout()

    const state = useAuthStore.getState()
    expect(state.user).toBeNull()
    expect(state.token).toBeNull()
    expect(state.refreshToken).toBeNull()
    expect(state.error).toBeNull()

    // Deja que se resuelvan los imports dinámicos que logout() dispara
    // (mockeados arriba) antes de terminar el test.
    await new Promise((resolve) => setTimeout(resolve, 0))
  })

  describe("checkAuth (PR-54)", () => {
    const session = { token: "t", refreshToken: "r", user: { id: 1, username: "a", email: "", role: "viewer", is_active: true } }

    it.each([401, 403])("cierra la sesión con %i", async (status) => {
      useAuthStore.setState(session)
      vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ ok: false, status }))

      expect(await useAuthStore.getState().checkAuth()).toBe(false)
      expect(useAuthStore.getState().token).toBeNull()
    })

    it.each([429, 500, 503])("conserva la sesión con %i (error transitorio)", async (status) => {
      useAuthStore.setState(session)
      vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ ok: false, status }))

      expect(await useAuthStore.getState().checkAuth()).toBe(true)
      expect(useAuthStore.getState().token).toBe("t")
    })

    it("conserva la sesión sin red", async () => {
      useAuthStore.setState(session)
      vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("Failed to fetch")))

      expect(await useAuthStore.getState().checkAuth()).toBe(true)
      expect(useAuthStore.getState().token).toBe("t")
    })

    it("cierra la sesión si el backend responde authenticated: false", async () => {
      useAuthStore.setState(session)
      vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ ok: true, status: 200, json: async () => ({ authenticated: false }) }))

      expect(await useAuthStore.getState().checkAuth()).toBe(false)
      expect(useAuthStore.getState().token).toBeNull()
    })
  })
})
