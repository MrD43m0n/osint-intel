import { useAuthStore } from "../store/useAuthStore"

export const API_BASE = "/api"

export const FORBIDDEN_EVENT = "osint:forbidden"

export function notifyForbidden(detail?: string): void {
  if (typeof window !== "undefined") {
    window.dispatchEvent(
      new CustomEvent(FORBIDDEN_EVENT, {
        detail: detail || "No tienes permisos para realizar esta acción.",
      }),
    )
  }
}

export function authHeaders(): Record<string, string> {
  const token = useAuthStore.getState().token
  return {
    "Content-Type": "application/json",
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
  }
}

export async function apiFetch(url: string, options?: RequestInit): Promise<Response> {
  const token = useAuthStore.getState().token
  const res = await fetch(url, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...options?.headers,
    },
  })
  if (res.status === 403) {
    notifyForbidden()
  }
  if (res.status === 401 && useAuthStore.getState().refreshToken) {
    const refreshed = await useAuthStore.getState().refreshAuth()
    if (refreshed) {
      const newToken = useAuthStore.getState().token
      return fetch(url, {
        ...options,
        headers: {
          "Content-Type": "application/json",
          ...(newToken ? { Authorization: `Bearer ${newToken}` } : {}),
          ...options?.headers,
        },
      })
    }
    useAuthStore.getState().logout()
  }
  return res
}
const DEFAULT_TIMEOUT = 30000

interface ApiError {
  status: number
  detail: string
  raw: Response
}

class ApiClient {
  private baseURL: string

  constructor(baseURL: string) {
    this.baseURL = baseURL
  }

  private getToken(): string | null {
    return useAuthStore.getState().token
  }

  private getHeaders(headers?: Record<string, string>, isFormData = false): Record<string, string> {
    const token = this.getToken()
    return {
      ...(isFormData ? {} : { "Content-Type": "application/json" }),
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...headers,
    }
  }

  private async handleResponse<T>(res: Response): Promise<T> {
    if (res.status === 204) return undefined as unknown as T
    if (!res.ok) {
      let detail = `Error del servidor (${res.status})`
      try {
        const body = await res.json()
        detail = body?.detail || detail
      } catch {
        try {
          detail = await res.text()
        } catch {
          /* ignore */
        }
      }
      if (res.status === 403) {
        notifyForbidden(detail)
      }
      const error: ApiError = { status: res.status, detail, raw: res }
      throw error
    }
    return res.json() as Promise<T>
  }

  private async request<T>(
    method: string,
    path: string,
    body?: unknown,
    options?: { headers?: Record<string, string>; timeout?: number; raw?: boolean },
  ): Promise<T> {
    const url = `${this.baseURL}${path}`
    const controller = new AbortController()
    const timeoutId = setTimeout(() => controller.abort(), options?.timeout ?? DEFAULT_TIMEOUT)
    const isFormData = typeof FormData !== "undefined" && body instanceof FormData

    try {
      let res = await fetch(url, {
        method,
        headers: this.getHeaders(options?.headers, isFormData),
        body: body ? (isFormData ? (body as FormData) : JSON.stringify(body)) : undefined,
        signal: controller.signal,
      })

      if (res.status === 401 && useAuthStore.getState().refreshToken) {
        const refreshed = await useAuthStore.getState().refreshAuth()
        if (refreshed) {
          const newHeaders = this.getHeaders(options?.headers, isFormData)
          res = await fetch(url, {
            method,
            headers: newHeaders,
            body: body ? (isFormData ? (body as FormData) : JSON.stringify(body)) : undefined,
            signal: controller.signal,
          })
        } else {
          useAuthStore.getState().logout()
          throw { status: 401, detail: "Sesión expirada", raw: res } as ApiError
        }
      }

      clearTimeout(timeoutId)

      if (options?.raw) return res as unknown as T
      return this.handleResponse<T>(res)
    } catch (err: unknown) {
      clearTimeout(timeoutId)
      if (err && typeof err === "object" && "status" in err) throw err
      if (err instanceof DOMException && err.name === "AbortError") {
        throw { status: 408, detail: "Tiempo de espera agotado", raw: null as unknown as Response } as ApiError
      }
      throw { status: 0, detail: (err as Error).message || "Error de conexión", raw: null as unknown as Response } as ApiError
    }
  }

  get<T>(path: string, options?: { headers?: Record<string, string>; timeout?: number }) {
    return this.request<T>("GET", path, undefined, options)
  }

  post<T>(path: string, body?: unknown, options?: { headers?: Record<string, string>; timeout?: number }) {
    return this.request<T>("POST", path, body, options)
  }

  patch<T>(path: string, body?: unknown, options?: { headers?: Record<string, string>; timeout?: number }) {
    return this.request<T>("PATCH", path, body, options)
  }

  put<T>(path: string, body?: unknown, options?: { headers?: Record<string, string>; timeout?: number }) {
    return this.request<T>("PUT", path, body, options)
  }

  delete<T>(path: string, options?: { headers?: Record<string, string>; timeout?: number }) {
    return this.request<T>("DELETE", path, undefined, options)
  }

  async downloadFile(path: string, filename?: string): Promise<void> {
    const res = await this.request<Response>("GET", path, undefined, { raw: true })
    const blob = await res.blob()
    const url = URL.createObjectURL(blob)
    const a = document.createElement("a")
    a.href = url
    a.download = filename || `download_${Date.now()}`
    a.click()
    URL.revokeObjectURL(url)
  }
}

export const api = new ApiClient(API_BASE)

export type { ApiError }
export type { ApiError as ApiErrorType }
