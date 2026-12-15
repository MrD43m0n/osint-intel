import { describe, it, expect, beforeEach, vi } from "vitest"
import { render, screen, waitFor } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import { AuditPage } from "./AuditPage"
import { useAuthStore } from "../../store/useAuthStore"

const adminAuthState = {
  user: { id: 1, username: "admin", email: "admin@test.com", role: "admin", is_active: true },
  token: "test-token",
  refreshToken: null,
}

function mockFetchOnce(response: { ok: boolean; json?: () => Promise<unknown> }) {
  vi.stubGlobal("fetch", vi.fn().mockResolvedValue(response))
}

const sampleLogs = [
  {
    id: 1,
    user_id: 1,
    username: "admin",
    action: "user.login",
    resource: null,
    detail: "login exitoso",
    ip_address: "127.0.0.1",
    created_at: "2026-01-01T10:00:00Z",
  },
  {
    id: 2,
    user_id: 2,
    username: "analyst1",
    action: "user.delete",
    resource: null,
    detail: "eliminó usuario",
    ip_address: "127.0.0.1",
    created_at: "2026-01-02T10:00:00Z",
  },
]

describe("AuditPage", () => {
  beforeEach(() => {
    useAuthStore.setState({ user: null, token: null, refreshToken: null })
    vi.unstubAllGlobals()
  })

  it("muestra el mensaje de acceso restringido cuando el usuario no es admin", () => {
    useAuthStore.setState({ user: { id: 2, username: "viewer", email: "v@test.com", role: "viewer", is_active: true }, token: "t" })
    mockFetchOnce({ ok: true, json: async () => ({ logs: [], total: 0 }) })

    render(<AuditPage />)

    expect(screen.getByText("Acceso restringido a administradores")).toBeInTheDocument()
  })

  it("muestra el estado de carga antes de recibir los registros (no renderiza la tabla todavía)", () => {
    useAuthStore.setState(adminAuthState)
    vi.stubGlobal("fetch", vi.fn().mockReturnValue(new Promise(() => {})))

    render(<AuditPage />)

    expect(screen.getByText("Auditoría de Accesos")).toBeInTheDocument()
    expect(screen.queryByLabelText("Registro de auditoría")).not.toBeInTheDocument()
  })

  it("renderiza los registros de auditoría recibidos del backend", async () => {
    useAuthStore.setState(adminAuthState)
    mockFetchOnce({ ok: true, json: async () => ({ logs: sampleLogs, total: 2 }) })

    render(<AuditPage />)

    await waitFor(() => expect(screen.getByText("admin")).toBeInTheDocument())
    expect(screen.getByText("analyst1")).toBeInTheDocument()
    expect(screen.getByText("user.login")).toBeInTheDocument()
    expect(screen.getByText("user.delete")).toBeInTheDocument()
    expect(screen.getByText("2 registros")).toBeInTheDocument()
  })

  it("al cambiar el filtro de acción vuelve a solicitar los registros con el filtro aplicado", async () => {
    useAuthStore.setState(adminAuthState)
    const fetchMock = vi.fn().mockResolvedValue({ ok: true, json: async () => ({ logs: sampleLogs, total: 2 }) })
    vi.stubGlobal("fetch", fetchMock)

    const user = userEvent.setup()
    render(<AuditPage />)

    await waitFor(() => expect(screen.getByText("admin")).toBeInTheDocument())

    await user.selectOptions(screen.getByLabelText("Filtrar por acción"), "user.login")

    await waitFor(() =>
      expect(fetchMock).toHaveBeenLastCalledWith(
        expect.stringContaining("action=user.login"),
        expect.anything()
      )
    )
  })

  it("muestra los controles de paginación y permite avanzar de página", async () => {
    useAuthStore.setState(adminAuthState)
    const fetchMock = vi.fn().mockResolvedValue({ ok: true, json: async () => ({ logs: sampleLogs, total: 120 }) })
    vi.stubGlobal("fetch", fetchMock)

    const user = userEvent.setup()
    render(<AuditPage />)

    await waitFor(() => expect(screen.getByText("Página 1 de 3")).toBeInTheDocument())

    const prevButton = screen.getByLabelText("Página anterior")
    expect(prevButton).toBeDisabled()

    await user.click(screen.getByLabelText("Página siguiente"))

    await waitFor(() => expect(screen.getByText("Página 2 de 3")).toBeInTheDocument())
    expect(fetchMock).toHaveBeenLastCalledWith(expect.stringContaining("skip=50"), expect.anything())
  })
})
