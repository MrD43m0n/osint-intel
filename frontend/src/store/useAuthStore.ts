import { create } from "zustand"
import { persist } from "zustand/middleware"
import { API_BASE } from "../utils/api"

interface User {
  id: number
  username: string
  email: string
  role: string
  is_active: boolean
}

interface AuthState {
  user: User | null
  token: string | null
  refreshToken: string | null
  isLoading: boolean
  error: string | null
  login: (username: string, password: string) => Promise<void>
  logout: () => void
  checkAuth: () => Promise<boolean>
  refreshAuth: () => Promise<boolean>
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set, get) => ({
      user: null,
      token: null,
      refreshToken: null,
      isLoading: false,
      error: null,

      login: async (username: string, password: string) => {
        set({ isLoading: true, error: null })
        try {
          const res = await fetch(`${API_BASE}/auth/login`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ username, password }),
          })
          let body: Record<string, unknown> | null = null
          try {
            body = await res.json()
          } catch {
            // empty body
          }
          if (!res.ok) {
            const detail = body?.detail as string | undefined
            throw new Error(detail || `Error del servidor (${res.status})`)
          }
          if (!body || !body.access_token) {
            throw new Error("Respuesta inválida del servidor — verificar que el backend esté corriendo")
          }
          set({
            user: body.user as User | null,
            token: body.access_token as string,
            refreshToken: body.refresh_token as string,
            isLoading: false,
          })
        } catch (e) {
          set({ error: (e as Error).message, isLoading: false })
          throw e
        }
      },

      logout: () => {
        set({ user: null, token: null, refreshToken: null, error: null })
        // Reset all stores — dynamic import to avoid circular deps
        import("./useCopStore").then((m) => m.useCopStore.getState().reset?.())
        import("./useRiskStore").then((m) => m.useRiskStore.getState().reset?.())
        import("./useSitrepStore").then((m) => m.useSitrepStore.getState().reset?.())
        import("./useResourceStore").then((m) => m.useResourceStore.getState().reset?.())
      },

      refreshAuth: async () => {
        const { refreshToken } = get()
        if (!refreshToken) return false
        try {
          const res = await fetch(`${API_BASE}/auth/refresh`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ refresh_token: refreshToken }),
          })
          if (!res.ok) {
            set({ user: null, token: null, refreshToken: null })
            return false
          }
          const data = await res.json()
          set({ token: data.access_token })
          return true
        } catch {
          set({ user: null, token: null, refreshToken: null })
          return false
        }
      },

      checkAuth: async () => {
        const { token } = get()
        if (!token) return false
        try {
          const res = await fetch(`${API_BASE}/auth/check`, {
            headers: { Authorization: `Bearer ${token}` },
          })
          // Solo 401/403 significan sesión inválida. Un 429 o un 5xx es un problema
          // transitorio del servidor: antes cerraba la sesión del analista (PR-54).
          if (res.status === 401 || res.status === 403) {
            set({ user: null, token: null, refreshToken: null })
            return false
          }
          if (!res.ok) return true
          const data = await res.json()
          if (data.authenticated) return true
          set({ user: null, token: null, refreshToken: null })
          return false
        } catch {
          // Sin red no se puede comprobar; se conserva la sesión en vez de mostrar el login.
          return true
        }
      },
    }),
    {
      name: "osint-auth",
      partialize: (state) => ({ user: state.user, token: state.token, refreshToken: state.refreshToken }),
    }
  )
)
