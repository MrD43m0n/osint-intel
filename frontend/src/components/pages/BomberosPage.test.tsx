import { describe, it, expect, beforeEach, vi } from "vitest"
import { render, screen, waitFor, within } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import type { ReactNode } from "react"
import { BomberosPage } from "./BomberosPage"
import { useAuthStore } from "../../store/useAuthStore"
import type { BomberoResponse } from "../../types/bomberos"

// react-leaflet/leaflet dependen de medidas reales del DOM (ResizeObserver, tamaños de
// contenedor, overlays de popup) que jsdom no soporta. Mockeamos aquí el módulo
// "react-leaflet" completo para poder testear filtros, listas y paneles laterales de
// BomberosPage sin pelear contra Leaflet/Canvas en jsdom. `Marker` expone un botón propio
// (fuera de `children`) para simular el click sobre el marcador sin interferir con los
// botones que BomberosPage renderiza dentro del Popup (p. ej. "Importar a COP").
vi.mock("react-leaflet", () => ({
  MapContainer: ({ children }: { children?: ReactNode }) => <div data-testid="map-container">{children}</div>,
  TileLayer: () => null,
  Marker: ({
    children,
    eventHandlers,
    position,
  }: {
    children?: ReactNode
    eventHandlers?: { click?: () => void }
    position: [number, number]
  }) => (
    <div data-testid={`marker-${position[0]}-${position[1]}`}>
      <button aria-label={`seleccionar-marcador-${position[0]}-${position[1]}`} onClick={() => eventHandlers?.click?.()}>
        marcador
      </button>
      {children}
    </div>
  ),
  Popup: ({ children }: { children?: ReactNode }) => <div data-testid="popup">{children}</div>,
  useMap: () => ({ fitBounds: vi.fn() }),
}))

function mockFetchResponse(data: Partial<BomberoResponse> = {}, ok = true) {
  return { ok, json: async () => ({ incidents: [], total: 0, total_raw: 0, ...data }) }
}

const sampleIncidents = [
  {
    id: "1001",
    fecha: "2026-01-01 10:00",
    direccion: "Av. Arequipa 123",
    distrito: "Miraflores",
    lat: -12.1,
    lng: -77.03,
    tipo: "Incendio",
    detalle: "Incendio en vivienda",
    estado: "ATENDIENDO",
    maquinas: ["B-10", "B-22"],
    tiene_mapa: true,
  },
  {
    id: "1002",
    fecha: "2026-01-01 09:00",
    direccion: "Jr. Lima 456",
    distrito: "San Isidro",
    lat: -12.09,
    lng: -77.04,
    tipo: "Emergencia Médica",
    detalle: "Atención médica de emergencia",
    estado: "CERRADO",
    maquinas: [],
    tiene_mapa: true,
  },
  {
    id: "1003",
    fecha: "2026-01-01 08:00",
    direccion: "Sin coordenadas",
    distrito: "Surco",
    lat: null,
    lng: null,
    tipo: "Rescate",
    detalle: "Rescate sin coordenadas registradas",
    estado: "ATENDIENDO",
    maquinas: [],
    tiene_mapa: false,
  },
]

describe("BomberosPage", () => {
  beforeEach(() => {
    useAuthStore.setState({ token: null, refreshToken: null, user: null })
    vi.unstubAllGlobals()
    vi.restoreAllMocks()
  })

  it("muestra 'Cargando...' en el botón de actualizar mientras se obtienen los datos", () => {
    vi.stubGlobal("fetch", vi.fn().mockReturnValue(new Promise(() => {})))

    render(<BomberosPage />)

    expect(screen.getByText("Cargando...")).toBeInTheDocument()
  })

  it("renderiza los incidentes obtenidos del backend con sus contadores de activas/cerradas", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(mockFetchResponse({ incidents: sampleIncidents, total: 3, total_raw: 3 })))

    render(<BomberosPage />)

    // El filtrado (y por tanto los marcadores) se recalcula en un efecto separado
    // del que fija `incidents`; se espera explícitamente a que ese efecto corra
    // para no depender de que ambos renders terminen dentro de la misma espera.
    await waitFor(() => expect(screen.getByTestId("marker--12.1--77.03")).toBeInTheDocument())
    expect(screen.getByText("3 incidentes")).toBeInTheDocument()
    expect(screen.getByText("2 activas")).toBeInTheDocument()
    expect(screen.getByText("1 cerradas")).toBeInTheDocument()
    expect(screen.getByTestId("marker--12.09--77.04")).toBeInTheDocument()
    // Fix aplicado: BomberosPage ahora filtra por lat/lng no nulos antes de mapear
    // `filtered` a <Marker>, igual que ya hacía FitBounds. El incidente sin
    // coordenadas (Surco, lat/lng null) no debe generar ningún <Marker>, pero sí
    // sigue apareciendo en la lista lateral "Incidentes recientes" (que no depende
    // de tener coordenadas).
    expect(screen.queryByTestId("marker-null-null")).not.toBeInTheDocument()
    const recientesList = screen.getByText("Incidentes recientes").nextElementSibling as HTMLElement
    expect(within(recientesList).getByText("Surco")).toBeInTheDocument()
  })

  it("muestra el mensaje vacío implícito (0 incidentes) cuando el backend responde sin datos", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(mockFetchResponse()))

    render(<BomberosPage />)

    await waitFor(() => expect(screen.getByText("0 incidentes")).toBeInTheDocument())
  })

  it("deja la lista de incidentes vacía sin lanzar excepción cuando la respuesta HTTP falla", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(mockFetchResponse({}, false)))

    render(<BomberosPage />)

    await waitFor(() => expect(screen.getByText("0 incidentes")).toBeInTheDocument())
  })

  it("deja la lista de incidentes vacía sin lanzar excepción cuando el fetch rechaza (error de red)", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new Error("network down")))

    render(<BomberosPage />)

    await waitFor(() => expect(screen.getByText("0 incidentes")).toBeInTheDocument())
  })

  it("filtra los incidentes por texto de búsqueda", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(mockFetchResponse({ incidents: sampleIncidents, total: 3, total_raw: 3 })))

    const user = userEvent.setup()
    render(<BomberosPage />)
    await waitFor(() => expect(screen.getByTestId("marker--12.1--77.03")).toBeInTheDocument())

    await user.type(screen.getByLabelText("Buscar incidentes de bomberos"), "miraflores")

    // "Miraflores" queda tanto en el ítem de la lista lateral como en el popup del
    // marcador filtrado (su "Distrito: Miraflores" cuenta como nodo de texto propio
    // para la coincidencia de react-testing-library), por eso se usa getAllByText.
    // El filtrado corre en un efecto separado del evento de tipeo: se espera a que
    // los distritos excluidos desaparezcan antes de afirmar el resto.
    await waitFor(() => expect(screen.queryByText("San Isidro")).not.toBeInTheDocument())
    expect(screen.queryByText("Surco")).not.toBeInTheDocument()
    expect(screen.getAllByText("Miraflores").length).toBeGreaterThanOrEqual(1)
  })

  it("filtra los incidentes por estado", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(mockFetchResponse({ incidents: sampleIncidents, total: 3, total_raw: 3 })))

    const user = userEvent.setup()
    render(<BomberosPage />)
    await waitFor(() => expect(screen.getByTestId("marker--12.1--77.03")).toBeInTheDocument())

    await user.selectOptions(screen.getByLabelText("Filtrar por estado"), "CERRADO")

    await waitFor(() => expect(screen.queryByText("Miraflores")).not.toBeInTheDocument())
    expect(screen.queryByText("Surco")).not.toBeInTheDocument()
    expect(screen.getAllByText("San Isidro").length).toBeGreaterThanOrEqual(1)
  })

  it("filtra los incidentes por tipo", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(mockFetchResponse({ incidents: sampleIncidents, total: 3, total_raw: 3 })))

    const user = userEvent.setup()
    render(<BomberosPage />)
    await waitFor(() => expect(screen.getByTestId("marker--12.1--77.03")).toBeInTheDocument())

    await user.selectOptions(screen.getByLabelText("Filtrar por tipo"), "Rescate")

    await waitFor(() => expect(screen.queryByText("Miraflores")).not.toBeInTheDocument())
    expect(screen.getAllByText("Surco").length).toBeGreaterThanOrEqual(1)
  })

  it("al cambiar las fechas desde/hasta vuelve a solicitar los datos con esos parámetros", async () => {
    const fetchMock = vi.fn().mockResolvedValue(mockFetchResponse({ incidents: [], total: 0, total_raw: 0 }))
    vi.stubGlobal("fetch", fetchMock)

    const user = userEvent.setup()
    render(<BomberosPage />)
    await waitFor(() => expect(fetchMock).toHaveBeenCalledTimes(1))

    await user.type(screen.getByLabelText("Fecha desde"), "2026-01-01")

    await waitFor(() =>
      expect(fetchMock).toHaveBeenLastCalledWith(expect.stringContaining("desde=2026-01-01"), expect.anything())
    )

    await user.type(screen.getByLabelText("Fecha hasta"), "2026-01-31")

    await waitFor(() =>
      expect(fetchMock).toHaveBeenLastCalledWith(expect.stringContaining("hasta=2026-01-31"), expect.anything())
    )
  })

  it("al hacer click en 'Actualizar' vuelve a solicitar los datos", async () => {
    const fetchMock = vi.fn().mockResolvedValue(mockFetchResponse({ incidents: sampleIncidents, total: 3, total_raw: 3 }))
    vi.stubGlobal("fetch", fetchMock)

    const user = userEvent.setup()
    render(<BomberosPage />)
    await waitFor(() => expect(fetchMock).toHaveBeenCalledTimes(1))

    await user.click(screen.getByText("Actualizar"))

    await waitFor(() => expect(fetchMock).toHaveBeenCalledTimes(2))
  })

  it("al hacer click en un incidente de la lista lateral lo selecciona y muestra el panel de detalle", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(mockFetchResponse({ incidents: sampleIncidents, total: 3, total_raw: 3 })))

    const user = userEvent.setup()
    render(<BomberosPage />)
    await waitFor(() => expect(screen.getByTestId("marker--12.1--77.03")).toBeInTheDocument())

    // Se acota al contenedor de "Incidentes recientes" porque el popup del marcador
    // también renderiza "Distrito: Miraflores" (coincide como texto para RTL).
    const recientesList = screen.getByText("Incidentes recientes").nextElementSibling as HTMLElement
    await user.click(within(recientesList).getByText("Miraflores"))

    // El popup del marcador también renderiza "#1001"/"Incendio en vivienda"; se acota
    // la búsqueda al panel de "Incidente seleccionado" para evitar coincidencias duplicadas.
    const panel = screen.getByText("Incidente seleccionado").closest("div")!
    expect(within(panel).getByText("#1001")).toBeInTheDocument()
    expect(within(panel).getByText("Incendio en vivienda")).toBeInTheDocument()
    expect(within(panel).getByText("🚒 B-10")).toBeInTheDocument()
    expect(within(panel).getByText("🚒 B-22")).toBeInTheDocument()
  })

  it("al hacer click en un marcador del mapa selecciona ese incidente", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(mockFetchResponse({ incidents: sampleIncidents, total: 3, total_raw: 3 })))

    const user = userEvent.setup()
    render(<BomberosPage />)
    await waitFor(() => expect(screen.getByLabelText("seleccionar-marcador--12.09--77.04")).toBeInTheDocument())

    await user.click(screen.getByLabelText("seleccionar-marcador--12.09--77.04"))

    const panel = screen.getByText("Incidente seleccionado").closest("div")!
    expect(within(panel).getByText("#1002")).toBeInTheDocument()
  })

  it("renderiza el resumen por tipo con los conteos correctos", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(mockFetchResponse({ incidents: sampleIncidents, total: 3, total_raw: 3 })))

    render(<BomberosPage />)
    await waitFor(() => expect(screen.getByText("3 incidentes")).toBeInTheDocument())

    const resumenList = screen.getByText("Resumen por tipo").nextElementSibling as HTMLElement
    const incendioRow = within(resumenList).getByText("Incendio").closest("div")!
    expect(within(incendioRow).getByText("1")).toBeInTheDocument()
    const accidenteRow = within(resumenList).getByText("Accidente Vehicular").closest("div")!
    expect(within(accidenteRow).getByText("0")).toBeInTheDocument()
  })

  it("al hacer click en 'Importar a COP' desde el popup del marcador llama al endpoint de creación de incidentes", async () => {
    const fetchMock = vi.fn().mockResolvedValue(mockFetchResponse({ incidents: sampleIncidents, total: 3, total_raw: 3 }))
    vi.stubGlobal("fetch", fetchMock)

    const user = userEvent.setup()
    render(<BomberosPage />)
    await waitFor(() => expect(screen.getByTestId("marker--12.1--77.03")).toBeInTheDocument())

    const marker = screen.getByTestId("marker--12.1--77.03")
    await user.click(within(marker).getByText("Importar a COP"))

    await waitFor(() =>
      expect(fetchMock).toHaveBeenLastCalledWith(
        "/api/c2/incidents",
        expect.objectContaining({ method: "POST" })
      )
    )
    const lastCall = fetchMock.mock.calls[fetchMock.mock.calls.length - 1] as [string, RequestInit]
    const body = JSON.parse(lastCall[1].body as string)
    expect(body).toMatchObject({
      title: "Incendio - Miraflores",
      incident_type: "bomberos",
      severity: "alto",
      external_id: "1001",
    })
  })
})
