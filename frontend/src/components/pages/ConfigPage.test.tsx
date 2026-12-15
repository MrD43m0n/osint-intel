import { describe, it, expect, beforeEach, vi } from "vitest"
import { render, screen } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import { ConfigPage } from "./ConfigPage"
import { ThemeProvider } from "../../context/ThemeContext"

function renderWithTheme() {
  return render(
    <ThemeProvider>
      <ConfigPage />
    </ThemeProvider>
  )
}

describe("ConfigPage", () => {
  beforeEach(() => {
    localStorage.clear()
    // jsdom no implementa matchMedia; ThemeContext lo usa para detectar el tema preferido.
    vi.stubGlobal("matchMedia", vi.fn().mockImplementation((query: string) => ({
      matches: false,
      media: query,
      onchange: null,
      addListener: vi.fn(),
      removeListener: vi.fn(),
      addEventListener: vi.fn(),
      removeEventListener: vi.fn(),
      dispatchEvent: vi.fn(),
    })))
  })

  it("renderiza el título y la pestaña 'General' activa por defecto", () => {
    renderWithTheme()

    expect(screen.getByText("Configuración")).toBeInTheDocument()
    expect(screen.getByRole("tab", { name: "General" })).toHaveAttribute("aria-selected", "true")
    expect(screen.getByText("Configuración General")).toBeInTheDocument()
  })

  it("muestra el valor por defecto del nombre del sistema", () => {
    renderWithTheme()
    expect(screen.getByLabelText("Nombre del sistema")).toHaveValue("OSINT Intel")
  })

  it("alterna el modo oscuro al hacer click en el switch y actualiza aria-checked", async () => {
    const user = userEvent.setup()
    renderWithTheme()

    const toggle = screen.getByLabelText("Alternar modo oscuro")
    const before = toggle.getAttribute("aria-checked")

    await user.click(toggle)

    expect(toggle.getAttribute("aria-checked")).not.toBe(before)
  })

  it("cambia a la pestaña 'Base de Datos' y muestra sus campos", async () => {
    const user = userEvent.setup()
    renderWithTheme()

    await user.click(screen.getByRole("tab", { name: "Base de Datos" }))

    expect(screen.getByRole("tab", { name: "Base de Datos" })).toHaveAttribute("aria-selected", "true")
    expect(screen.getByText("Configuración de Base de Datos")).toBeInTheDocument()
    expect(screen.getByLabelText("URL de PostgreSQL")).toHaveValue("postgresql://usuario:contraseña@localhost:5432/nombre_db")
    expect(screen.getByRole("button", { name: "Probar Conexión" })).toBeInTheDocument()
    // La pestaña General ya no debe estar visible
    expect(screen.queryByText("Configuración General")).not.toBeInTheDocument()
  })

  it("cambia a la pestaña 'Alertas' y muestra los umbrales de riesgo", async () => {
    const user = userEvent.setup()
    renderWithTheme()

    await user.click(screen.getByRole("tab", { name: "Alertas" }))

    expect(screen.getByText("Configuración de Alertas")).toBeInTheDocument()
    expect(screen.getByLabelText("Umbral de riesgo alto")).toHaveValue(0.6)
    expect(screen.getByLabelText("Umbral crítico")).toHaveValue(0.8)
    expect(screen.getByLabelText("Alternar notificaciones push")).toHaveAttribute("aria-checked", "true")
  })

  it("cambia a la pestaña 'Mapa' y muestra el centro y zoom inicial", async () => {
    const user = userEvent.setup()
    renderWithTheme()

    await user.click(screen.getByRole("tab", { name: "Mapa" }))

    expect(screen.getByText("Configuración de Mapa")).toBeInTheDocument()
    expect(screen.getByLabelText("Centro del mapa")).toHaveValue("-12.0464, -77.0428")
    expect(screen.getByLabelText("Zoom inicial")).toHaveValue(6)
  })

  it("cambia a la pestaña 'API & Kafka' y muestra las URLs de infraestructura", async () => {
    const user = userEvent.setup()
    renderWithTheme()

    await user.click(screen.getByRole("tab", { name: "API & Kafka" }))

    expect(screen.getByText("Configuración API & Kafka")).toBeInTheDocument()
    expect(screen.getByLabelText("URL de Kafka")).toHaveValue("localhost:9092")
    expect(screen.getByLabelText("URL de Redis")).toHaveValue("redis://localhost:6379/0")
    expect(screen.getByRole("button", { name: "Reiniciar Pipeline" })).toBeInTheDocument()
  })

  it("lanza un error si ConfigPage se renderiza fuera de un ThemeProvider", () => {
    const originalError = console.error
    console.error = () => {}
    expect(() => render(<ConfigPage />)).toThrow("useTheme must be used within ThemeProvider")
    console.error = originalError
  })
})
