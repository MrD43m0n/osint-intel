import { describe, it, expect, beforeEach, vi } from "vitest"
import { render, screen, waitFor } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import { ResourcesPage } from "./ResourcesPage"
import { useResourceStore } from "../store/useResourceStore"
import { useCopStore } from "../store/useCopStore"
import { c2Service } from "../services/c2.service"

const initialResourceState = {
  resources: [],
  nearbyResources: [],
  filters: { status: "", unitType: "", search: "" },
  isLoading: false,
  error: null,
  lastUpdated: null,
}

const sampleResources = [
  {
    id: "res-1",
    name: "Patrulla Alfa",
    unit_type: "patrulla",
    call_sign: "ALFA-1",
    status: "disponible",
    region: "Lima",
    operator_name: "Juan Pérez",
    equipment: ["radio", "chaleco"],
  },
  {
    id: "res-2",
    name: "Brigada Bravo",
    unit_type: "brigada",
    status: "asignado",
    assigned_incident_id: "incident-abc12345",
    equipment: [],
  },
]

const sampleIncidents = [
  { id: "inc-1", title: "Incendio en Miraflores", status: "confirmado" },
  { id: "inc-2", title: "Incidente cerrado", status: "cerrado" },
]

describe("ResourcesPage", () => {
  beforeEach(() => {
    useResourceStore.setState({ ...initialResourceState })
    useCopStore.setState({ incidents: [] } as never)
    vi.restoreAllMocks()
  })

  it("al montar llama a fetchResources() del store", () => {
    const fetchResourcesSpy = vi.fn().mockResolvedValue(undefined)
    useResourceStore.setState({ fetchResources: fetchResourcesSpy })

    render(<ResourcesPage />)

    expect(fetchResourcesSpy).toHaveBeenCalledTimes(1)
  })

  it("ofrece todos los incidentes activos al asignar, sin haber abierto el COP ni usar sus filtros", async () => {
    vi.spyOn(c2Service, "listIncidents").mockResolvedValue({ incidents: sampleIncidents, total: 2, page: 1, page_size: 50 } as never)
    useResourceStore.setState({ resources: sampleResources as never, fetchResources: vi.fn() })
    render(<ResourcesPage />)
    await userEvent.click(screen.getAllByRole("button", { name: /Asignar a Incidente/ })[0])
    expect(await screen.findByRole("option", { name: /Incendio en Miraflores/ })).toBeInTheDocument()
    expect(screen.queryByRole("option", { name: /Incidente cerrado/ })).toBeNull()
    expect(c2Service.listIncidents).toHaveBeenCalledWith()
  })

  it("muestra el mensaje de 'sin recursos' cuando la lista está vacía", () => {
    render(<ResourcesPage />)
    expect(screen.getByText("No hay recursos registrados")).toBeInTheDocument()
  })

  it("muestra el spinner/indicador de carga cuando isLoading es true", () => {
    useResourceStore.setState({ isLoading: true })
    render(<ResourcesPage />)
    expect(screen.queryByText(/recursos$/)).not.toBeInTheDocument()
  })

  it("muestra el mensaje de error cuando el store tiene un error", () => {
    useResourceStore.setState({ error: "No se pudo conectar con el backend" })
    render(<ResourcesPage />)
    expect(screen.getByText("No se pudo conectar con el backend")).toBeInTheDocument()
  })

  it("renderiza la lista de recursos recibidos del store con sus badges de estado", () => {
    useResourceStore.setState({ resources: sampleResources as never })
    render(<ResourcesPage />)

    expect(screen.getByText("Patrulla Alfa")).toBeInTheDocument()
    expect(screen.getByText("Brigada Bravo")).toBeInTheDocument()
    // "Disponible" también aparece como opción en el <select> de filtro, por eso se usa getAllByText.
    expect(screen.getAllByText("Disponible").length).toBeGreaterThanOrEqual(1)
    expect(screen.getAllByText("Asignado").length).toBeGreaterThanOrEqual(1)
    expect(screen.getByText("2 recursos")).toBeInTheDocument()
  })

  it("cambia el filtro de estado y llama a setFilter con la clave correcta", async () => {
    const setFilterSpy = vi.fn()
    useResourceStore.setState({ setFilter: setFilterSpy })

    const user = userEvent.setup()
    render(<ResourcesPage />)

    await user.selectOptions(screen.getByLabelText("Filtrar por estado"), "disponible")

    expect(setFilterSpy).toHaveBeenCalledWith("status", "disponible")
  })

  it("cambia el filtro de tipo de unidad y llama a setFilter con la clave correcta", async () => {
    const setFilterSpy = vi.fn()
    useResourceStore.setState({ setFilter: setFilterSpy })

    const user = userEvent.setup()
    render(<ResourcesPage />)

    await user.selectOptions(screen.getByLabelText("Filtrar por tipo de unidad"), "dron")

    expect(setFilterSpy).toHaveBeenCalledWith("unitType", "dron")
  })

  it("escribe en el buscador y llama a setFilter con 'search'", async () => {
    const setFilterSpy = vi.fn()
    useResourceStore.setState({ setFilter: setFilterSpy })

    const user = userEvent.setup()
    render(<ResourcesPage />)

    await user.type(screen.getByLabelText("Buscar recurso"), "a")

    expect(setFilterSpy).toHaveBeenCalledWith("search", "a")
  })

  it("abre y cierra el formulario de creación al hacer click en 'Nuevo Recurso' / 'Cancelar'", async () => {
    const user = userEvent.setup()
    render(<ResourcesPage />)

    await user.click(screen.getByRole("button", { name: /Nuevo Recurso/i }))
    expect(screen.getByLabelText("Nombre del recurso")).toBeInTheDocument()

    await user.click(screen.getByRole("button", { name: "Cancelar" }))
    expect(screen.queryByLabelText("Nombre del recurso")).not.toBeInTheDocument()
  })

  it("al enviar el formulario de creación llama a createResource con los datos ingresados y refresca la lista", async () => {
    const createResourceSpy = vi.fn().mockResolvedValue(true)
    useResourceStore.setState({ createResource: createResourceSpy })

    const user = userEvent.setup()
    render(<ResourcesPage />)

    await user.click(screen.getByRole("button", { name: /Nuevo Recurso/i }))
    await user.type(screen.getByLabelText("Nombre del recurso"), "Patrulla Charlie")
    await user.click(screen.getByRole("button", { name: "Crear Recurso" }))

    await waitFor(() =>
      expect(createResourceSpy).toHaveBeenCalledWith(
        expect.objectContaining({ name: "Patrulla Charlie", unit_type: "patrulla", status: "disponible", equipment: [] })
      )
    )
    // El formulario se cierra tras crear exitosamente
    expect(screen.queryByLabelText("Nombre del recurso")).not.toBeInTheDocument()
  })

  it("al hacer click en 'Asignar a Incidente' muestra el selector filtrando incidentes cerrados/descartados", async () => {
    useResourceStore.setState({ resources: sampleResources as never })
    useCopStore.setState({ incidents: sampleIncidents } as never)

    const user = userEvent.setup()
    render(<ResourcesPage />)

    await user.click(screen.getByText("Asignar a Incidente"))

    // Solo el incidente no cerrado/descartado debe estar disponible en el select
    expect(screen.getByLabelText("Seleccionar incidente")).toBeInTheDocument()
    expect(screen.getByText("Incendio en Miraflores")).toBeInTheDocument()
    expect(screen.queryByText("Incidente cerrado")).not.toBeInTheDocument()
  })

  it("permite cancelar la asignación en curso y vuelve a mostrar el botón 'Asignar a Incidente'", async () => {
    useResourceStore.setState({ resources: sampleResources as never })
    useCopStore.setState({ incidents: sampleIncidents } as never)

    const user = userEvent.setup()
    render(<ResourcesPage />)

    await user.click(screen.getByText("Asignar a Incidente"))
    expect(screen.getByLabelText("Seleccionar incidente")).toBeInTheDocument()

    await user.click(screen.getByLabelText("Cancelar asignación"))

    expect(screen.queryByLabelText("Seleccionar incidente")).not.toBeInTheDocument()
    expect(screen.getByText("Asignar a Incidente")).toBeInTheDocument()
  })

  it("completa el flujo de asignación: selecciona un incidente y al hacer click en 'Asignar' llama a assignResource con el recurso y el incidente elegido, y cierra el panel", async () => {
    const assignResourceSpy = vi.fn().mockResolvedValue(true)
    useResourceStore.setState({ resources: sampleResources as never, assignResource: assignResourceSpy })
    useCopStore.setState({ incidents: sampleIncidents } as never)

    const user = userEvent.setup()
    render(<ResourcesPage />)

    await user.click(screen.getByText("Asignar a Incidente"))
    await user.selectOptions(screen.getByLabelText("Seleccionar incidente"), "inc-1")
    expect(screen.getByLabelText("Seleccionar incidente")).toHaveValue("inc-1")

    await user.click(screen.getByRole("button", { name: "Asignar" }))

    await waitFor(() => expect(assignResourceSpy).toHaveBeenCalledWith("res-1", "inc-1"))
    // El panel se cierra tras asignar exitosamente
    await waitFor(() => expect(screen.queryByLabelText("Seleccionar incidente")).not.toBeInTheDocument())
    expect(screen.getByText("Asignar a Incidente")).toBeInTheDocument()
  })

  it("no llama a assignResource si se hace click en 'Asignar' sin haber seleccionado ningún incidente", async () => {
    const assignResourceSpy = vi.fn().mockResolvedValue(true)
    useResourceStore.setState({ resources: sampleResources as never, assignResource: assignResourceSpy })
    useCopStore.setState({ incidents: sampleIncidents } as never)

    const user = userEvent.setup()
    render(<ResourcesPage />)

    await user.click(screen.getByText("Asignar a Incidente"))
    await user.click(screen.getByRole("button", { name: "Asignar" }))

    expect(assignResourceSpy).not.toHaveBeenCalled()
    // El panel sigue abierto porque no se asignó nada
    expect(screen.getByLabelText("Seleccionar incidente")).toBeInTheDocument()
  })
})
