import { describe, it, expect, beforeEach, vi } from "vitest"
import { render, screen } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import { LoginPage } from "./LoginPage"
import { useAuthStore } from "../../store/useAuthStore"

const initialState = {
  user: null,
  token: null,
  refreshToken: null,
  isLoading: false,
  error: null,
}

describe("LoginPage", () => {
  beforeEach(() => {
    useAuthStore.setState({ ...initialState })
    localStorage.clear()
    vi.restoreAllMocks()
  })

  it("renderiza los campos de usuario y contraseña, y el botón de ingresar", () => {
    render(<LoginPage />)
    expect(screen.getByLabelText("Nombre de usuario")).toBeInTheDocument()
    expect(screen.getByLabelText("Contraseña")).toBeInTheDocument()
    expect(screen.getByRole("button", { name: "Ingresar" })).toBeInTheDocument()
  })

  it("al enviar el formulario llama a login con usuario y contraseña ingresados", async () => {
    const loginSpy = vi.fn().mockResolvedValue(undefined)
    useAuthStore.setState({ login: loginSpy })

    const user = userEvent.setup()
    render(<LoginPage />)

    await user.type(screen.getByLabelText("Nombre de usuario"), "usuario-prueba")
    await user.type(screen.getByLabelText("Contraseña"), "Prueba-clave-123")
    await user.click(screen.getByRole("button", { name: "Ingresar" }))

    expect(loginSpy).toHaveBeenCalledWith("usuario-prueba", "Prueba-clave-123")
  })

  it("muestra el mensaje de error cuando el store tiene un error", () => {
    useAuthStore.setState({ error: "Credenciales inválidas" })
    render(<LoginPage />)
    expect(screen.getByText("Credenciales inválidas")).toBeInTheDocument()
  })

  it("deshabilita el botón y muestra 'Ingresando...' mientras isLoading es true", () => {
    useAuthStore.setState({ isLoading: true })
    render(<LoginPage />)
    const button = screen.getByRole("button", { name: "Ingresando..." })
    expect(button).toBeDisabled()
  })
})
