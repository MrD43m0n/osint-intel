import { describe, it, expect, vi, beforeEach } from "vitest"
import { render, screen } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import { CopToolbar } from "./CopToolbar"
import { useCopStore } from "../../store/useCopStore"

describe("CopToolbar", () => {
  beforeEach(() => {
    useCopStore.setState(useCopStore.getInitialState())
  })

  it("renderiza la barra de búsqueda y los filtros con los valores del store", () => {
    useCopStore.setState({
      filters: { severity: "critico", status: "", incidentType: "", region: "", timeRange: "1_hours", search: "lima" },
    })

    render(<CopToolbar onToggleFullscreen={vi.fn()} isFullscreen={false} />)

    expect(screen.getByLabelText("Buscar incidentes")).toHaveValue("lima")
    expect(screen.getByLabelText("Filtrar por severidad")).toHaveValue("critico")
    expect(screen.getByLabelText("Filtrar por rango de tiempo")).toHaveValue("1_hours")
  })

  it("al escribir en la búsqueda llama a setFilter con 'search'", async () => {
    const setFilter = vi.fn()
    useCopStore.setState({ setFilter })
    const user = userEvent.setup()
    render(<CopToolbar onToggleFullscreen={vi.fn()} isFullscreen={false} />)

    await user.type(screen.getByLabelText("Buscar incidentes"), "a")

    expect(setFilter).toHaveBeenCalledWith("search", "a")
  })

  it("al presionar Enter en la búsqueda llama a fetchIncidents", async () => {
    const fetchIncidents = vi.fn()
    useCopStore.setState({ fetchIncidents })
    const user = userEvent.setup()
    render(<CopToolbar onToggleFullscreen={vi.fn()} isFullscreen={false} />)

    await user.type(screen.getByLabelText("Buscar incidentes"), "{Enter}")

    expect(fetchIncidents).toHaveBeenCalled()
  })

  it("al cambiar la severidad llama a setFilter y a fetchIncidents", async () => {
    const setFilter = vi.fn()
    const fetchIncidents = vi.fn()
    useCopStore.setState({ setFilter, fetchIncidents })
    const user = userEvent.setup()
    render(<CopToolbar onToggleFullscreen={vi.fn()} isFullscreen={false} />)

    await user.selectOptions(screen.getByLabelText("Filtrar por severidad"), "critico")

    expect(setFilter).toHaveBeenCalledWith("severity", "critico")
    expect(fetchIncidents).toHaveBeenCalled()
  })

  it("al cambiar el rango de tiempo llama a setFilter y a fetchIncidents", async () => {
    const setFilter = vi.fn()
    const fetchIncidents = vi.fn()
    useCopStore.setState({ setFilter, fetchIncidents })
    const user = userEvent.setup()
    render(<CopToolbar onToggleFullscreen={vi.fn()} isFullscreen={false} />)

    await user.selectOptions(screen.getByLabelText("Filtrar por rango de tiempo"), "24_hours")

    expect(setFilter).toHaveBeenCalledWith("timeRange", "24_hours")
    expect(fetchIncidents).toHaveBeenCalled()
  })

  it("al hacer click en 'Actualizar' llama a fetchIncidents, fetchKpis y fetchTimeline", async () => {
    const fetchIncidents = vi.fn()
    const fetchKpis = vi.fn()
    const fetchTimeline = vi.fn()
    useCopStore.setState({ fetchIncidents, fetchKpis, fetchTimeline })
    const user = userEvent.setup()
    render(<CopToolbar onToggleFullscreen={vi.fn()} isFullscreen={false} />)

    await user.click(screen.getByText("Actualizar"))

    expect(fetchIncidents).toHaveBeenCalled()
    expect(fetchKpis).toHaveBeenCalled()
    expect(fetchTimeline).toHaveBeenCalled()
  })

  it("al hacer click en el botón de pantalla completa llama a onToggleFullscreen", async () => {
    const onToggleFullscreen = vi.fn()
    const user = userEvent.setup()
    render(<CopToolbar onToggleFullscreen={onToggleFullscreen} isFullscreen={false} />)

    await user.click(screen.getByLabelText("Pantalla completa"))

    expect(onToggleFullscreen).toHaveBeenCalledTimes(1)
  })

  it("muestra el ícono de maximizar cuando no está en pantalla completa y el título correspondiente", () => {
    render(<CopToolbar onToggleFullscreen={vi.fn()} isFullscreen={false} />)
    expect(screen.getByLabelText("Pantalla completa")).toHaveAttribute("title", "Pantalla completa")
  })

  it("muestra el título de salir cuando está en pantalla completa", () => {
    render(<CopToolbar onToggleFullscreen={vi.fn()} isFullscreen={true} />)
    expect(screen.getByLabelText("Pantalla completa")).toHaveAttribute("title", "Salir de pantalla completa")
  })

  it("no muestra el indicador de notificaciones cuando notifications es 0", () => {
    useCopStore.setState({ notifications: 0 })
    render(<CopToolbar onToggleFullscreen={vi.fn()} isFullscreen={false} />)
    expect(screen.queryByText(/nuevo/)).not.toBeInTheDocument()
  })

  it("muestra el indicador de notificaciones en singular cuando hay 1", () => {
    useCopStore.setState({ notifications: 1 })
    render(<CopToolbar onToggleFullscreen={vi.fn()} isFullscreen={false} />)
    expect(screen.getByText("1 nuevo")).toBeInTheDocument()
  })

  it("muestra el indicador de notificaciones en plural cuando hay más de 1", () => {
    useCopStore.setState({ notifications: 3 })
    render(<CopToolbar onToggleFullscreen={vi.fn()} isFullscreen={false} />)
    expect(screen.getByText("3 nuevos")).toBeInTheDocument()
  })
})
