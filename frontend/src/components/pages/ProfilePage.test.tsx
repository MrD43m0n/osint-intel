import { describe, it, expect, beforeEach, vi } from "vitest"
import { render, screen, waitFor } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import { ProfilePage } from "./ProfilePage"
import { useAuthStore } from "../../store/useAuthStore"

const authState = {
  user: { id: 1, username: "analista1", email: "analista1@test.com", role: "analyst", is_active: true },
  token: "test-token",
  refreshToken: null,
}

function mockFetchOnce(response: { ok: boolean; json?: () => Promise<unknown> }) {
  vi.stubGlobal("fetch", vi.fn().mockResolvedValue(response))
}

describe("ProfilePage", () => {
  beforeEach(() => {
    useAuthStore.setState(authState)
    vi.unstubAllGlobals()
  })

  it("renderiza los datos del usuario actual en los campos de información personal", () => {
    render(<ProfilePage />)

    expect(screen.getByText("Mi Perfil")).toBeInTheDocument()
    expect(screen.getByLabelText("Nombre de usuario")).toHaveValue("analista1")
    expect(screen.getByLabelText("Correo electrónico")).toHaveValue("analista1@test.com")
  })

  it("al enviar el formulario de perfil llama a PUT /auth/me con los datos editados y muestra mensaje de éxito", async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ id: 1, username: "analista1-editado", email: "analista1@test.com", role: "analyst", is_active: true }),
    })
    vi.stubGlobal("fetch", fetchMock)

    const user = userEvent.setup()
    render(<ProfilePage />)

    const usernameInput = screen.getByLabelText("Nombre de usuario")
    await user.clear(usernameInput)
    await user.type(usernameInput, "analista1-editado")
    await user.click(screen.getByRole("button", { name: "Guardar Cambios" }))

    await waitFor(() =>
      expect(fetchMock).toHaveBeenCalledWith(
        "/api/auth/me",
        expect.objectContaining({
          method: "PUT",
          body: JSON.stringify({ username: "analista1-editado", email: "analista1@test.com" }),
        })
      )
    )
    await waitFor(() => expect(screen.getByText("Perfil actualizado")).toBeInTheDocument())
    expect(useAuthStore.getState().user?.username).toBe("analista1-editado")
  })

  it("muestra un mensaje de error si el backend rechaza la actualización del perfil", async () => {
    mockFetchOnce({ ok: false, json: async () => ({ detail: "El correo ya está en uso" }) })

    const user = userEvent.setup()
    render(<ProfilePage />)

    await user.click(screen.getByRole("button", { name: "Guardar Cambios" }))

    await waitFor(() => expect(screen.getByText("El correo ya está en uso")).toBeInTheDocument())
  })

  it("valida que la nueva contraseña y su confirmación coincidan antes de llamar al backend", async () => {
    const fetchMock = vi.fn()
    vi.stubGlobal("fetch", fetchMock)

    const user = userEvent.setup()
    render(<ProfilePage />)

    await user.type(screen.getByLabelText("Contraseña actual"), "actual123")
    await user.type(screen.getByLabelText("Nueva contraseña"), "nuevaPass1")
    await user.type(screen.getByLabelText("Confirmar nueva contraseña"), "otraPass2")
    await user.click(screen.getByRole("button", { name: "Cambiar Contraseña" }))

    expect(screen.getByText("Las contraseñas no coinciden")).toBeInTheDocument()
    expect(fetchMock).not.toHaveBeenCalled()
  })

  it("al cambiar la contraseña exitosamente llama a PUT /auth/me/password y limpia los campos", async () => {
    const fetchMock = vi.fn().mockResolvedValue({ ok: true, json: async () => ({}) })
    vi.stubGlobal("fetch", fetchMock)

    const user = userEvent.setup()
    render(<ProfilePage />)

    await user.type(screen.getByLabelText("Contraseña actual"), "actual123")
    await user.type(screen.getByLabelText("Nueva contraseña"), "nuevaPass1")
    await user.type(screen.getByLabelText("Confirmar nueva contraseña"), "nuevaPass1")
    await user.click(screen.getByRole("button", { name: "Cambiar Contraseña" }))

    await waitFor(() =>
      expect(fetchMock).toHaveBeenCalledWith(
        "/api/auth/me/password",
        expect.objectContaining({
          method: "PUT",
          body: JSON.stringify({ current_password: "actual123", new_password: "nuevaPass1" }),
        })
      )
    )
    await waitFor(() => expect(screen.getByText("Contraseña actualizada")).toBeInTheDocument())
    expect(screen.getByLabelText("Contraseña actual")).toHaveValue("")
    expect(screen.getByLabelText("Nueva contraseña")).toHaveValue("")
    expect(screen.getByLabelText("Confirmar nueva contraseña")).toHaveValue("")
  })

  it("muestra un mensaje de error si el backend rechaza el cambio de contraseña", async () => {
    mockFetchOnce({ ok: false, json: async () => ({ detail: "Contraseña actual incorrecta" }) })

    const user = userEvent.setup()
    render(<ProfilePage />)

    await user.type(screen.getByLabelText("Contraseña actual"), "incorrecta")
    await user.type(screen.getByLabelText("Nueva contraseña"), "nuevaPass1")
    await user.type(screen.getByLabelText("Confirmar nueva contraseña"), "nuevaPass1")
    await user.click(screen.getByRole("button", { name: "Cambiar Contraseña" }))

    await waitFor(() => expect(screen.getByText("Contraseña actual incorrecta")).toBeInTheDocument())
  })

  it("alterna la visibilidad de la nueva contraseña al hacer click en el ícono de mostrar/ocultar", async () => {
    const user = userEvent.setup()
    render(<ProfilePage />)

    const newPasswordInput = screen.getByLabelText("Nueva contraseña")
    expect(newPasswordInput).toHaveAttribute("type", "password")

    await user.click(screen.getByLabelText("Mostrar u ocultar nueva contraseña"))

    expect(newPasswordInput).toHaveAttribute("type", "text")
  })
})
