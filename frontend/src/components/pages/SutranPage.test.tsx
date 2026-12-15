import { describe, it, expect, beforeEach, vi } from "vitest"
import { render, screen, waitFor, within } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import type { ReactNode } from "react"
import { SutranPage } from "./SutranPage"
import { useAuthStore } from "../../store/useAuthStore"
import type { SutranAlerta, SutranAlertasResponse } from "../../types/sutran"

// react-leaflet/leaflet dependen de medidas reales del DOM (ResizeObserver, tamaños de
// contenedor, overlays de popup) que jsdom no soporta. Igual que en BomberosPage.test.tsx,
// mockeamos aquí el módulo "react-leaflet" completo para poder testear filtros, listas y
// paneles laterales de SutranPage sin pelear contra Leaflet/Canvas en jsdom. `Marker` expone
// un botón propio (fuera de `children`) para simular el click sobre el marcador sin
// interferir con los botones que SutranPage renderiza dentro del Popup (p. ej. "Importar a
// COP").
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

function buildAlerta(overrides: Partial<SutranAlerta>): SutranAlerta {
  return {
    id: 1,
    estado: "Activa",
    motivo: "HUMANO",
    evento: "Evento genérico",
    afectacion: "Km 0",
    nombre_carretera: "Vía genérica",
    codigo_via: "PE-0",
    ubigeo: "000000",
    fecha_evento: "2026-01-01",
    fecha_actualizacion: "2026-01-01 00:00",
    fuente: "SUTRAN",
    tipo_alerta: "vial",
    visualizacion: "publica",
    alerta_activa_24h: "si",
    cant_pasajeros: 0,
    cant_mercancias: 0,
    latitud: -9.7,
    longitud: -75.0,
    tipo_estado: "normal",
    ...overrides,
  }
}

const alertaNormal = buildAlerta({
  id: 1,
  estado: "Activa",
  motivo: "HUMANO",
  evento: "Paro de transportistas",
  afectacion: "Km 50",
  nombre_carretera: "Panamericana Norte",
  codigo_via: "PE-1N",
  ubigeo: "150101",
  fecha_evento: "2026-01-01",
  fecha_actualizacion: "2026-01-01 10:00",
  fuente: "MTC",
  latitud: -9.7,
  longitud: -75.0,
  tipo_estado: "normal",
})

const alertaRestringida = buildAlerta({
  id: 2,
  estado: "Restringida",
  motivo: "CLIMATOLOGICO",
  evento: "Huaico en la vía",
  afectacion: "Km 120",
  nombre_carretera: "Carretera Central",
  codigo_via: "PE-3S",
  ubigeo: "150202",
  fecha_evento: "2026-01-02",
  fecha_actualizacion: "2026-01-02 11:00",
  fuente: "SUTRAN",
  cant_pasajeros: 50,
  cant_mercancias: 10,
  latitud: -11.0,
  longitud: -76.0,
  tipo_estado: "restringido",
})

const alertaInterrumpida = buildAlerta({
  id: 3,
  estado: "Interrumpida",
  motivo: "ACCIDENTES",
  evento: "Accidente de tránsito",
  afectacion: "Km 5",
  nombre_carretera: "Vía de Evitamiento",
  codigo_via: "PE-1S",
  ubigeo: "150303",
  fecha_evento: "2026-01-03",
  fecha_actualizacion: "2026-01-03 12:00",
  fuente: "PNP",
  latitud: -12.0,
  longitud: -77.0,
  tipo_estado: "interrumpido",
})

function mockFetchResponse(data: Partial<SutranAlertasResponse> = {}, ok = true) {
  const body: SutranAlertasResponse = {
    normal: [],
    restringido: [],
    interrumpido: [],
    fecha_hora_actualizacion: "",
    numeros: { num_alertas_normal: 0, num_alertas_restringido: 0, num_alertas_interrumpido: 0 },
    total_alertas: 0,
    ...data,
  }
  return { ok, json: async () => body }
}

const fullResponse: Partial<SutranAlertasResponse> = {
  normal: [alertaNormal],
  restringido: [alertaRestringida],
  interrumpido: [alertaInterrumpida],
  fecha_hora_actualizacion: "2026-01-03 12:00",
  numeros: { num_alertas_normal: 1, num_alertas_restringido: 1, num_alertas_interrumpido: 1 },
  total_alertas: 3,
}

describe("SutranPage", () => {
  beforeEach(() => {
    useAuthStore.setState({ token: null, refreshToken: null, user: null })
    vi.unstubAllGlobals()
    vi.restoreAllMocks()
  })

  it("muestra 'Cargando...' en el botón de actualizar mientras se obtienen los datos", () => {
    vi.stubGlobal("fetch", vi.fn().mockReturnValue(new Promise(() => {})))

    render(<SutranPage />)

    expect(screen.getByText("Cargando...")).toBeInTheDocument()
  })

  it("renderiza las alertas obtenidas del backend con sus contadores por estado", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(mockFetchResponse(fullResponse)))

    render(<SutranPage />)

    await waitFor(() => expect(screen.getByTestId("marker--9.7--75")).toBeInTheDocument())
    expect(screen.getByText("3 alertas")).toBeInTheDocument()
    expect(screen.getByTestId("marker--11--76")).toBeInTheDocument()
    expect(screen.getByTestId("marker--12--77")).toBeInTheDocument()
  })

  it("muestra 0 alertas cuando el backend responde sin datos", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(mockFetchResponse()))

    render(<SutranPage />)

    await waitFor(() => expect(screen.getByText("0 alertas")).toBeInTheDocument())
  })

  it("deja la lista de alertas vacía sin lanzar excepción cuando la respuesta HTTP falla", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(mockFetchResponse({}, false)))

    render(<SutranPage />)

    await waitFor(() => expect(screen.getByText("0 alertas")).toBeInTheDocument())
  })

  it("deja la lista de alertas vacía sin lanzar excepción cuando el fetch rechaza (error de red)", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new Error("network down")))

    render(<SutranPage />)

    await waitFor(() => expect(screen.getByText("0 alertas")).toBeInTheDocument())
  })

  it("filtra las alertas por texto de búsqueda", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(mockFetchResponse(fullResponse)))

    const user = userEvent.setup()
    render(<SutranPage />)
    await waitFor(() => expect(screen.getByTestId("marker--9.7--75")).toBeInTheDocument())

    await user.type(screen.getByLabelText("Buscar alertas de vía"), "huaico")

    await waitFor(() => expect(screen.queryByTestId("marker--9.7--75")).not.toBeInTheDocument())
    expect(screen.queryByTestId("marker--12--77")).not.toBeInTheDocument()
    expect(screen.getByTestId("marker--11--76")).toBeInTheDocument()
  })

  it("filtra las alertas por motivo", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(mockFetchResponse(fullResponse)))

    const user = userEvent.setup()
    render(<SutranPage />)
    await waitFor(() => expect(screen.getByTestId("marker--9.7--75")).toBeInTheDocument())

    await user.selectOptions(screen.getByLabelText("Filtrar por motivo"), "ACCIDENTES")

    await waitFor(() => expect(screen.queryByTestId("marker--9.7--75")).not.toBeInTheDocument())
    expect(screen.queryByTestId("marker--11--76")).not.toBeInTheDocument()
    expect(screen.getByTestId("marker--12--77")).toBeInTheDocument()
  })

  it("al cambiar las fechas desde/hasta vuelve a solicitar los datos con esos parámetros", async () => {
    const fetchMock = vi.fn().mockResolvedValue(mockFetchResponse())
    vi.stubGlobal("fetch", fetchMock)

    const user = userEvent.setup()
    render(<SutranPage />)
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
    const fetchMock = vi.fn().mockResolvedValue(mockFetchResponse(fullResponse))
    vi.stubGlobal("fetch", fetchMock)

    const user = userEvent.setup()
    render(<SutranPage />)
    await waitFor(() => expect(fetchMock).toHaveBeenCalledTimes(1))

    await user.click(screen.getByText("Actualizar"))

    await waitFor(() => expect(fetchMock).toHaveBeenCalledTimes(2))
  })

  it("al hacer click en una alerta de la lista lateral la selecciona y muestra el panel de detalle", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(mockFetchResponse(fullResponse)))

    const user = userEvent.setup()
    render(<SutranPage />)
    await waitFor(() => expect(screen.getByTestId("marker--9.7--75")).toBeInTheDocument())

    const recientesList = screen.getByText("Alertas recientes").nextElementSibling as HTMLElement
    await user.click(within(recientesList).getByText("Paro de transportistas"))

    const panel = screen.getByText("Alerta seleccionada").closest("div")!
    expect(within(panel).getByText("Panamericana Norte")).toBeInTheDocument()
    expect(within(panel).getByText("PE-1N")).toBeInTheDocument()
  })

  it("al hacer click en un marcador del mapa selecciona esa alerta", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(mockFetchResponse(fullResponse)))

    const user = userEvent.setup()
    render(<SutranPage />)
    await waitFor(() => expect(screen.getByLabelText("seleccionar-marcador--11--76")).toBeInTheDocument())

    await user.click(screen.getByLabelText("seleccionar-marcador--11--76"))

    const panel = screen.getByText("Alerta seleccionada").closest("div")!
    expect(within(panel).getByText("Carretera Central")).toBeInTheDocument()
  })

  it("renderiza el resumen por motivo con los conteos correctos", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(mockFetchResponse(fullResponse)))

    render(<SutranPage />)
    await waitFor(() => expect(screen.getByText("3 alertas")).toBeInTheDocument())

    const resumenList = screen.getByText("Resumen por motivo").nextElementSibling as HTMLElement
    const accidentesRow = within(resumenList).getByText("Accidentes").closest("div")!
    expect(within(accidentesRow).getByText("1")).toBeInTheDocument()
    expect(within(accidentesRow).getByText("1 int.")).toBeInTheDocument()
    const infraRow = within(resumenList).getByText("Infraestructura").closest("div")!
    expect(within(infraRow).getByText("0")).toBeInTheDocument()
  })

  it("al hacer click en 'Importar a COP' desde el popup del marcador llama al endpoint de creación de incidentes", async () => {
    const fetchMock = vi.fn().mockResolvedValue(mockFetchResponse(fullResponse))
    vi.stubGlobal("fetch", fetchMock)

    const user = userEvent.setup()
    render(<SutranPage />)
    await waitFor(() => expect(screen.getByTestId("marker--12--77")).toBeInTheDocument())

    const marker = screen.getByTestId("marker--12--77")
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
      title: "SUTRAN: Accidente de tránsito - Vía de Evitamiento",
      incident_type: "sutran",
      severity: "alto",
      external_id: 3,
    })
  })
})
