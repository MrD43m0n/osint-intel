import { describe, it, expect, beforeEach, vi } from "vitest"
import { render, screen, waitFor } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import { UsersPage } from "./UsersPage"
import { useAuthStore } from "../../store/useAuthStore"

const adminAuthState = {
  user: { id: 1, username: "admin", email: "admin@test.com", role: "admin", is_active: true },
  token: "test-token",
  refreshToken: null,
}

function mockFetchOnce(response: { ok: boolean; json?: () => Promise<unknown> }) {
  vi.stubGlobal("fetch", vi.fn().mockResolvedValue(response))
}

const sampleUsers = [
  {
    id: 1,
    username: "admin",
    email: "admin@test.com",
    role: "admin",
    is_active: true,
    created_at: "2026-01-01T10:00:00Z",
    last_login_at: "2026-01-05T10:00:00Z",
  },
  {
    id: 2,
    username: "analyst1",
    email: "analyst1@test.com",
    role: "analyst",
    is_active: false,
    created_at: "2026-01-02T10:00:00Z",
    last_login_at: null,
  },
]

describe("UsersPage", () => {
  beforeEach(() => {
    useAuthStore.setState({ user: null, token: null, refreshToken: null })
    vi.unstubAllGlobals()
  })

  it("muestra el mensaje de acceso restringido cuando el usuario no es admin", () => {
    useAuthStore.setState({ user: { id: 2, username: "viewer", email: "v@test.com", role: "viewer", is_active: true }, token: "t" })
    mockFetchOnce({ ok: true, json: async () => ({ users: [] }) })

    render(<UsersPage />)

    expect(screen.getByText("Acceso restringido a administradores")).toBeInTheDocument()
  })

  it("muestra el estado de carga antes de recibir los usuarios", () => {
    useAuthStore.setState(adminAuthState)
    vi.stubGlobal("fetch", vi.fn().mockReturnValue(new Promise(() => {})))

    render(<UsersPage />)

    expect(screen.queryByText("Usuarios")).not.toBeInTheDocument()
    expect(screen.queryByLabelText("Lista de usuarios")).not.toBeInTheDocument()
  })

  it("renderiza la lista de usuarios recibida del backend", async () => {
    useAuthStore.setState(adminAuthState)
    mockFetchOnce({ ok: true, json: async () => ({ users: sampleUsers }) })

    render(<UsersPage />)

    await waitFor(() => expect(screen.getByText("admin@test.com")).toBeInTheDocument())
    expect(screen.getByText("analyst1@test.com")).toBeInTheDocument()
    expect(screen.getByText("2 usuarios registrados")).toBeInTheDocument()
    expect(screen.getByText("Activo")).toBeInTheDocument()
    expect(screen.getByText("Inactivo")).toBeInTheDocument()
    expect(screen.getByText("Nunca")).toBeInTheDocument()
  })

  it("no muestra el botón de desactivar/activar para el propio usuario admin logueado", async () => {
    useAuthStore.setState(adminAuthState)
    mockFetchOnce({ ok: true, json: async () => ({ users: sampleUsers }) })

    render(<UsersPage />)

    await waitFor(() => expect(screen.getByText("admin@test.com")).toBeInTheDocument())
    // Solo debe existir un botón de alternar estado: el del usuario analyst1 (id=2)
    expect(screen.getAllByText("Activar")).toHaveLength(1)
    expect(screen.queryByText("Desactivar")).not.toBeInTheDocument()
  })

  it("abre y cierra el formulario de creación de usuario al hacer click en 'Nuevo Usuario' / 'Cancelar'", async () => {
    useAuthStore.setState(adminAuthState)
    mockFetchOnce({ ok: true, json: async () => ({ users: [] }) })

    const user = userEvent.setup()
    render(<UsersPage />)

    await waitFor(() => expect(screen.getByText("0 usuarios registrados")).toBeInTheDocument())

    await user.click(screen.getByRole("button", { name: /Nuevo Usuario/i }))
    expect(screen.getByLabelText("Nombre de usuario")).toBeInTheDocument()

    await user.click(screen.getByRole("button", { name: "Cancelar" }))
    expect(screen.queryByLabelText("Nombre de usuario")).not.toBeInTheDocument()
  })

  it("al enviar el formulario crea un usuario y refresca el listado", async () => {
    useAuthStore.setState(adminAuthState)
    const fetchMock = vi.fn()
      // fetchUsers inicial
      .mockResolvedValueOnce({ ok: true, json: async () => ({ users: [] }) })
      // createUser (POST)
      .mockResolvedValueOnce({ ok: true, json: async () => ({}) })
      // fetchUsers tras crear
      .mockResolvedValueOnce({ ok: true, json: async () => ({ users: sampleUsers }) })
    vi.stubGlobal("fetch", fetchMock)

    const user = userEvent.setup()
    render(<UsersPage />)

    await waitFor(() => expect(screen.getByText("0 usuarios registrados")).toBeInTheDocument())

    await user.click(screen.getByRole("button", { name: /Nuevo Usuario/i }))
    await user.type(screen.getByLabelText("Nombre de usuario"), "nuevo")
    await user.type(screen.getByLabelText("Correo electrónico"), "nuevo@test.com")
    await user.type(screen.getByLabelText("Contraseña"), "Password123!")
    await user.click(screen.getByRole("button", { name: "Crear" }))

    await waitFor(() => expect(screen.getByText("2 usuarios registrados")).toBeInTheDocument())

    expect(fetchMock).toHaveBeenNthCalledWith(
      2,
      "/api/users",
      expect.objectContaining({
        method: "POST",
        body: JSON.stringify({ username: "nuevo", email: "nuevo@test.com", password: "Password123!", role: "viewer" }),
      })
    )
    // El formulario se cierra tras crear exitosamente
    expect(screen.queryByLabelText("Nombre de usuario")).not.toBeInTheDocument()
  })

  it("al hacer click en 'Activar' llama a PATCH con is_active invertido y refresca el listado", async () => {
    useAuthStore.setState(adminAuthState)
    const fetchMock = vi.fn()
      .mockResolvedValueOnce({ ok: true, json: async () => ({ users: sampleUsers }) })
      .mockResolvedValueOnce({ ok: true, json: async () => ({}) })
      .mockResolvedValueOnce({ ok: true, json: async () => ({ users: sampleUsers }) })
    vi.stubGlobal("fetch", fetchMock)

    const user = userEvent.setup()
    render(<UsersPage />)

    await waitFor(() => expect(screen.getByText("Activar")).toBeInTheDocument())
    await user.click(screen.getByText("Activar"))

    await waitFor(() =>
      expect(fetchMock).toHaveBeenNthCalledWith(
        2,
        "/api/users/2",
        expect.objectContaining({ method: "PATCH", body: JSON.stringify({ is_active: true }) })
      )
    )
  })
})
