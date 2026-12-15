import { describe, it, expect, beforeEach, vi } from "vitest"
import { render, screen, waitFor, within } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import type { ReactNode } from "react"
import { SismosCnatUnificadoPage } from "./SismosCnatUnificadoPage"
import { useAuthStore } from "../../store/useAuthStore"
import type { SismoReporte, SismoUltimo } from "../../types/sismos"
import type { CnatEvento } from "../../types/cnat"

// react-leaflet/leaflet dependen de medidas reales del DOM (ResizeObserver, tamaños de
// contenedor, overlays de popup) que jsdom no soporta. Igual que en BomberosPage.test.tsx y
// SutranPage.test.tsx, mockeamos aquí el módulo "react-leaflet" completo para poder testear
// filtros, pestañas, listas y paneles laterales de SismosCnatUnificadoPage sin pelear contra
// Leaflet/Canvas en jsdom. El módulo "leaflet" (usado directamente vía `L.divIcon` /
// `L.latLngBounds` para los íconos y el autoencuadre) sí se deja real: solo construye objetos
// de configuración y no toca el DOM, por lo que corre sin problemas bajo jsdom (igual que en
// SutranPage/BomberosPage, que lo usan de la misma forma sin necesidad de mockearlo).
// `Marker` expone un botón propio (fuera de `children`) para simular el click sobre el
// marcador sin interferir con los botones que la página renderiza dentro del Popup (p. ej.
// "Importar a COP").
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

function buildSismo(overrides: Partial<SismoReporte>): SismoReporte {
  return {
    codigo: "0",
    latitud: -9.7,
    longitud: -75.0,
    magnitud: 4.0,
    profundidad: 10,
    referencia: "Referencia genérica",
    fecha_local: "2026-01-01 00:00:00",
    hora_local: "00:00:00",
    intensidad: "",
    mapa_url: "",
    informe_url: "",
    tipomagnitud: "ML",
    ...overrides,
  }
}

const sismo1 = buildSismo({
  codigo: "2026001",
  latitud: -9.7,
  longitud: -75.0,
  magnitud: 5.5,
  profundidad: 10,
  referencia: "25km SE de Lima",
  fecha_local: "2026-01-01 10:00:00",
  intensidad: "III",
  mapa_url: "https://example.com/mapa1",
  tipomagnitud: "ML",
})

const sismo2 = buildSismo({
  codigo: "2026002",
  latitud: -11.0,
  longitud: -76.0,
  magnitud: 6.8,
  profundidad: 35,
  referencia: "60km NO de Ica",
  fecha_local: "2026-01-02 08:00:00",
  intensidad: "IV",
  mapa_url: "https://example.com/mapa2",
  tipomagnitud: "Mw",
})

const ultimoSismo: SismoUltimo = {
  id: 1,
  codigo: "2026002",
  numero: 2,
  fecha_hora: "2026-01-02 08:00:00",
  magnitud: 6.8,
  referencia: "60km NO de Ica",
  latitud: -11.0,
  longitud: -76.0,
  profundidad: 35,
  intensidades: "IV",
  tipo_evento: "",
  created_at: "",
  simulacro: 0,
  mapa_sismico_url: "",
  mapa_acelerometrico_url: "",
}

function buildEvento(overrides: Partial<CnatEvento>): CnatEvento {
  return {
    id: 0,
    codigo: "0",
    fecha: "2026-01-01 00:00:00",
    tipo: "sismo",
    fuente: "CNAT",
    referencia: "Referencia genérica",
    magnitud: 4.0,
    profundidad: 10,
    latitud: -12.0,
    longitud: -77.0,
    region: "Lima",
    evaluacion: "Información",
    mode_tsunami: "inactivo",
    imagen: "",
    id_evaluation: "0",
    created_at: "",
    updated_at: "",
    ...overrides,
  }
}

const evento1 = buildEvento({
  id: 1,
  codigo: "CNAT001",
  fecha: "2026-01-03 09:00:00",
  fuente: "CNAT",
  referencia: "100km O de Tacna",
  magnitud: 7.2,
  profundidad: 20,
  latitud: -18.0,
  longitud: -71.0,
  region: "Tacna",
  evaluacion: "ALARMA DE TSUNAMI",
  imagen: "https://example.com/img1",
})

const evento2 = buildEvento({
  id: 2,
  codigo: "CNAT002",
  fecha: "2026-01-04 11:00:00",
  fuente: "IGP",
  referencia: "50km S de Callao",
  magnitud: 4.5,
  profundidad: null,
  latitud: -12.5,
  longitud: -77.2,
  region: "Callao",
  evaluacion: "Información sismológica",
  imagen: "",
})

/**
 * La página hace llamadas separadas a `/sismos/reportes`, `/sismos/ultimo`, `/cnat/eventos`
 * y, al importar a COP, a `/c2/incidents`. Este helper arma un mock de `fetch` que responde
 * según la URL, igual que el componente espera.
 */
function mockFetchImpl(
  options: {
    reportes?: SismoReporte[]
    ultimo?: SismoUltimo | null
    eventos?: CnatEvento[]
    reportesOk?: boolean
    ultimoOk?: boolean
    eventosOk?: boolean
  } = {}
) {
  const {
    reportes = [],
    ultimo = null,
    eventos = [],
    reportesOk = true,
    ultimoOk = true,
    eventosOk = true,
  } = options
  return vi.fn<(url: string, init?: RequestInit) => Promise<unknown>>((url) => {
    if (url.includes("/c2/incidents")) {
      return Promise.resolve({ ok: true, json: async () => ({}) })
    }
    if (url.includes("/sismos/reportes")) {
      return Promise.resolve({ ok: reportesOk, json: async () => ({ reportes }) })
    }
    if (url.includes("/sismos/ultimo")) {
      return Promise.resolve({ ok: ultimoOk, json: async () => ultimo })
    }
    if (url.includes("/cnat/eventos")) {
      return Promise.resolve({ ok: eventosOk, json: async () => ({ eventos }) })
    }
    return Promise.resolve({ ok: false, json: async () => ({}) })
  })
}

function expectSomeCallWith(fetchMock: ReturnType<typeof vi.fn>, substring: string) {
  return fetchMock.mock.calls.some(
    (call) => typeof call[0] === "string" && call[0].includes(substring)
  )
}

describe("SismosCnatUnificadoPage", () => {
  beforeEach(() => {
    useAuthStore.setState({ token: null, refreshToken: null, user: null })
    vi.unstubAllGlobals()
    vi.restoreAllMocks()
  })

  it("muestra 'Cargando...' en el botón de actualizar de sismos mientras se obtienen los datos", () => {
    vi.stubGlobal("fetch", vi.fn().mockReturnValue(new Promise(() => {})))

    render(<SismosCnatUnificadoPage />)

    expect(screen.getByText("Cargando...")).toBeInTheDocument()
  })

  it("arranca en la pestaña de sismos y renderiza los reportes con el último sismo en el subtítulo", async () => {
    vi.stubGlobal("fetch", mockFetchImpl({ reportes: [sismo1, sismo2], ultimo: ultimoSismo }))

    render(<SismosCnatUnificadoPage />)

    await waitFor(() => expect(screen.getByTestId("marker--9.7--75")).toBeInTheDocument())
    expect(screen.getByTestId("marker--11--76")).toBeInTheDocument()
    expect(screen.getByText("Sismos - Reportes del CENSIS")).toBeInTheDocument()
    expect(screen.getByText(/Último: M6.8 - 60km NO de Ica/)).toBeInTheDocument()
  })

  it("deja la lista de sismos vacía sin lanzar excepción cuando la respuesta HTTP de reportes falla", async () => {
    vi.stubGlobal("fetch", mockFetchImpl({ reportesOk: false }))

    render(<SismosCnatUnificadoPage />)

    await waitFor(() => expect(screen.queryByTestId("map-container")).toBeInTheDocument())
    expect(screen.queryByTestId(/marker-/)).not.toBeInTheDocument()
  })

  it("deja la lista de sismos vacía sin lanzar excepción cuando el fetch rechaza (error de red)", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new Error("network down")))

    render(<SismosCnatUnificadoPage />)

    await waitFor(() => expect(screen.getByText("Actualizar")).toBeInTheDocument())
    expect(screen.queryByTestId(/marker-/)).not.toBeInTheDocument()
  })

  it("filtra los sismos por texto de búsqueda (referencia/código/intensidad)", async () => {
    vi.stubGlobal("fetch", mockFetchImpl({ reportes: [sismo1, sismo2], ultimo: ultimoSismo }))

    const user = userEvent.setup()
    render(<SismosCnatUnificadoPage />)
    await waitFor(() => expect(screen.getByTestId("marker--9.7--75")).toBeInTheDocument())

    await user.type(screen.getByLabelText("Buscar sismos por referencia o código"), "Ica")

    await waitFor(() => expect(screen.queryByTestId("marker--9.7--75")).not.toBeInTheDocument())
    expect(screen.getByTestId("marker--11--76")).toBeInTheDocument()
  })

  it("filtra los sismos por magnitud mínima", async () => {
    vi.stubGlobal("fetch", mockFetchImpl({ reportes: [sismo1, sismo2], ultimo: ultimoSismo }))

    const user = userEvent.setup()
    render(<SismosCnatUnificadoPage />)
    await waitFor(() => expect(screen.getByTestId("marker--9.7--75")).toBeInTheDocument())

    await user.selectOptions(screen.getByLabelText("Magnitud mínima"), "≥ 6.0")

    await waitFor(() => expect(screen.queryByTestId("marker--9.7--75")).not.toBeInTheDocument())
    expect(screen.getByTestId("marker--11--76")).toBeInTheDocument()
  })

  it("al cambiar el año de sismos vuelve a solicitar los reportes con ese año", async () => {
    const fetchMock = mockFetchImpl({ reportes: [], ultimo: null })
    vi.stubGlobal("fetch", fetchMock)

    const user = userEvent.setup()
    render(<SismosCnatUnificadoPage />)
    await waitFor(() => expect(expectSomeCallWith(fetchMock, "/sismos/reportes")).toBe(true))

    await user.selectOptions(screen.getByLabelText("Seleccionar año"), "2025")

    await waitFor(() => expect(expectSomeCallWith(fetchMock, "year=2025")).toBe(true))
  })

  it("al cambiar las fechas desde/hasta de sismos vuelve a solicitar los datos con esos parámetros", async () => {
    const fetchMock = mockFetchImpl({ reportes: [], ultimo: null })
    vi.stubGlobal("fetch", fetchMock)

    const user = userEvent.setup()
    render(<SismosCnatUnificadoPage />)
    await waitFor(() => expect(fetchMock).toHaveBeenCalled())

    const desde = screen.getByLabelText("Fecha desde (sismos)")
    await user.clear(desde)
    await user.type(desde, "2026-02-01")

    await waitFor(() => expect(expectSomeCallWith(fetchMock, "fecha_desde=2026-02-01")).toBe(true))

    const hasta = screen.getByLabelText("Fecha hasta (sismos)")
    await user.clear(hasta)
    await user.type(hasta, "2026-02-28")

    await waitFor(() => expect(expectSomeCallWith(fetchMock, "fecha_hasta=2026-02-28")).toBe(true))
  })

  it("al hacer click en 'Actualizar' (sismos) vuelve a solicitar los datos", async () => {
    const fetchMock = mockFetchImpl({ reportes: [sismo1], ultimo: ultimoSismo })
    vi.stubGlobal("fetch", fetchMock)

    const user = userEvent.setup()
    render(<SismosCnatUnificadoPage />)
    await waitFor(() => expect(fetchMock).toHaveBeenCalledTimes(2))

    await user.click(screen.getByText("Actualizar"))

    await waitFor(() => expect(fetchMock).toHaveBeenCalledTimes(4))
  })

  it("al hacer click en un marcador de sismo lo selecciona y muestra el panel de detalle", async () => {
    vi.stubGlobal("fetch", mockFetchImpl({ reportes: [sismo1, sismo2], ultimo: ultimoSismo }))

    const user = userEvent.setup()
    render(<SismosCnatUnificadoPage />)
    await waitFor(() => expect(screen.getByLabelText("seleccionar-marcador--11--76")).toBeInTheDocument())

    await user.click(screen.getByLabelText("seleccionar-marcador--11--76"))

    const panel = screen.getByText("Sismo seleccionado").closest("div")!
    expect(within(panel).getByText("60km NO de Ica")).toBeInTheDocument()
    expect(within(panel).getByText("2026002")).toBeInTheDocument()
  })

  it("al hacer click en un sismo de la lista 'Sismos recientes' lo selecciona", async () => {
    vi.stubGlobal("fetch", mockFetchImpl({ reportes: [sismo1, sismo2], ultimo: ultimoSismo }))

    const user = userEvent.setup()
    render(<SismosCnatUnificadoPage />)
    await waitFor(() => expect(screen.getByTestId("marker--9.7--75")).toBeInTheDocument())

    const recientesList = screen.getByText("Sismos recientes").nextElementSibling as HTMLElement
    await user.click(within(recientesList).getByText("25km SE de Lima"))

    const panel = screen.getByText("Sismo seleccionado").closest("div")!
    expect(within(panel).getByText("25km SE de Lima")).toBeInTheDocument()
  })

  it("renderiza la distribución por magnitud con los conteos correctos", async () => {
    vi.stubGlobal("fetch", mockFetchImpl({ reportes: [sismo1, sismo2], ultimo: ultimoSismo }))

    render(<SismosCnatUnificadoPage />)
    await waitFor(() => expect(screen.getByTestId("marker--9.7--75")).toBeInTheDocument())

    const distribucion = screen.getByText("Distribución").nextElementSibling as HTMLElement
    const moderadoRow = within(distribucion).getByText("Moderado").closest("div")!
    expect(within(moderadoRow).getByText("1")).toBeInTheDocument()
    const fuerteRow = within(distribucion).getByText("Fuerte").closest("div")!
    expect(within(fuerteRow).getByText("1")).toBeInTheDocument()
  })

  it("al hacer click en 'Importar a COP' desde el popup de un sismo llama al endpoint de creación de incidentes", async () => {
    const fetchMock = mockFetchImpl({ reportes: [sismo1], ultimo: ultimoSismo })
    vi.stubGlobal("fetch", fetchMock)

    const user = userEvent.setup()
    render(<SismosCnatUnificadoPage />)
    await waitFor(() => expect(screen.getByTestId("marker--9.7--75")).toBeInTheDocument())

    const marker = screen.getByTestId("marker--9.7--75")
    await user.click(within(marker).getByText("Importar a COP"))

    await waitFor(() => expect(expectSomeCallWith(fetchMock, "/c2/incidents")).toBe(true))
    const postCall = fetchMock.mock.calls.find((call) => call[0] === "/api/c2/incidents") as [string, RequestInit]
    const body = JSON.parse(postCall[1].body as string)
    expect(body).toMatchObject({
      title: "Sismo M5.5 - 25km SE de Lima",
      incident_type: "sismo",
      severity: "alto",
      external_id: "2026001",
      lat: -9.7,
      lng: -75.0,
    })
  })

  it("al hacer click en 'Tsunamis' cambia a esa vista y solicita los eventos de CNAT", async () => {
    const fetchMock = mockFetchImpl({ eventos: [evento1, evento2] })
    vi.stubGlobal("fetch", fetchMock)

    const user = userEvent.setup()
    render(<SismosCnatUnificadoPage />)
    await waitFor(() => expect(screen.getByText("Sismos - Reportes del CENSIS")).toBeInTheDocument())

    await user.click(screen.getByLabelText("Ver tsunamis"))

    expect(screen.getByText("CNAT - Alerta de Tsunamis")).toBeInTheDocument()
    await waitFor(() => expect(screen.getByTestId("marker--18--71")).toBeInTheDocument())
    expect(screen.getByTestId("marker--12.5--77.2")).toBeInTheDocument()
    expect(screen.getByText(/Dirección de Hidrografía y Navegación/)).toBeInTheDocument()
  })

  it("en la vista de tsunamis filtra por texto de búsqueda y por magnitud mínima", async () => {
    vi.stubGlobal("fetch", mockFetchImpl({ eventos: [evento1, evento2] }))

    const user = userEvent.setup()
    render(<SismosCnatUnificadoPage />)
    await user.click(screen.getByLabelText("Ver tsunamis"))
    await waitFor(() => expect(screen.getByTestId("marker--18--71")).toBeInTheDocument())

    await user.type(screen.getByLabelText("Buscar tsunamis"), "Callao")

    await waitFor(() => expect(screen.queryByTestId("marker--18--71")).not.toBeInTheDocument())
    expect(screen.getByTestId("marker--12.5--77.2")).toBeInTheDocument()
  })

  it("en la vista de tsunamis, al desmarcar 'Solo Perú' vuelve a solicitar los datos con solo_peru=false", async () => {
    const fetchMock = mockFetchImpl({ eventos: [] })
    vi.stubGlobal("fetch", fetchMock)

    const user = userEvent.setup()
    render(<SismosCnatUnificadoPage />)
    await user.click(screen.getByLabelText("Ver tsunamis"))
    await waitFor(() => expect(expectSomeCallWith(fetchMock, "solo_peru=true")).toBe(true))

    await user.click(screen.getByLabelText("Solo Perú"))

    await waitFor(() => expect(expectSomeCallWith(fetchMock, "solo_peru=false")).toBe(true))
  })

  it("en la vista de tsunamis, al cambiar la magnitud mínima vuelve a solicitar los datos con magnitud_min", async () => {
    const fetchMock = mockFetchImpl({ eventos: [] })
    vi.stubGlobal("fetch", fetchMock)

    const user = userEvent.setup()
    render(<SismosCnatUnificadoPage />)
    await user.click(screen.getByLabelText("Ver tsunamis"))
    await waitFor(() => expect(fetchMock).toHaveBeenCalled())

    await user.selectOptions(screen.getByLabelText("Magnitud mínima (tsunamis)"), "≥ 6.0")

    await waitFor(() => expect(expectSomeCallWith(fetchMock, "magnitud_min=6")).toBe(true))
  })

  it("en la vista de tsunamis, al hacer click en un marcador lo selecciona y muestra el panel de detalle", async () => {
    vi.stubGlobal("fetch", mockFetchImpl({ eventos: [evento1, evento2] }))

    const user = userEvent.setup()
    render(<SismosCnatUnificadoPage />)
    await user.click(screen.getByLabelText("Ver tsunamis"))
    await waitFor(() => expect(screen.getByLabelText("seleccionar-marcador--12.5--77.2")).toBeInTheDocument())

    await user.click(screen.getByLabelText("seleccionar-marcador--12.5--77.2"))

    const panel = screen.getByText("Evento seleccionado").closest("div")!
    expect(within(panel).getByText("50km S de Callao")).toBeInTheDocument()
    expect(within(panel).getByText("CNAT002")).toBeInTheDocument()
  })

  it("en la vista de tsunamis renderiza las evaluaciones con los conteos correctos", async () => {
    vi.stubGlobal("fetch", mockFetchImpl({ eventos: [evento1, evento2] }))

    const user = userEvent.setup()
    render(<SismosCnatUnificadoPage />)
    await user.click(screen.getByLabelText("Ver tsunamis"))
    await waitFor(() => expect(screen.getByTestId("marker--18--71")).toBeInTheDocument())

    const evaluaciones = screen.getByText("Evaluaciones").nextElementSibling as HTMLElement
    const alarmaRow = within(evaluaciones).getByText("ALARMA").closest("div")!
    expect(within(alarmaRow).getByText("1")).toBeInTheDocument()
    const infoRow = within(evaluaciones).getByText("Información").closest("div")!
    expect(within(infoRow).getByText("1")).toBeInTheDocument()
  })

  it("al hacer click en 'Importar a COP' desde el popup de un tsunami llama al endpoint de creación de incidentes", async () => {
    const fetchMock = mockFetchImpl({ eventos: [evento1] })
    vi.stubGlobal("fetch", fetchMock)

    const user = userEvent.setup()
    render(<SismosCnatUnificadoPage />)
    await user.click(screen.getByLabelText("Ver tsunamis"))
    await waitFor(() => expect(screen.getByTestId("marker--18--71")).toBeInTheDocument())

    const marker = screen.getByTestId("marker--18--71")
    await user.click(within(marker).getByText("Importar a COP"))

    await waitFor(() => expect(expectSomeCallWith(fetchMock, "/c2/incidents")).toBe(true))
    const postCall = fetchMock.mock.calls.find((call) => call[0] === "/api/c2/incidents") as [string, RequestInit]
    const body = JSON.parse(postCall[1].body as string)
    expect(body).toMatchObject({
      title: "Tsunami M7.2 - Tacna",
      incident_type: "tsunami",
      severity: "critico",
      external_id: "CNAT001",
      lat: -18.0,
      lng: -71.0,
    })
  })

  // Bug conocido (no corregido aquí, solo documentado): `getTsunamiLabel` comprueba
  // `includes("ALERTA")` antes que `includes("CANCELACI")`. Las evaluaciones reales de CNAT
  // suelen tener el formato "Cancelación de Alerta de Tsunami", que contiene la subcadena
  // "ALERTA" y por lo tanto cae en la rama "ALERTA" (naranja) en vez de "Cancelada" (verde).
  // Este test fija el comportamiento actual (buggy) para que un cambio de clasificación no
  // pase inadvertido; si se corrige el orden de las condiciones, este test deberá actualizarse.
  it("[bug conocido] clasifica una evaluación de 'Cancelación de Alerta' como 'ALERTA' en vez de 'Cancelada'", async () => {
    const eventoCancelado = buildEvento({
      id: 3,
      codigo: "CNAT003",
      referencia: "Evento cancelado",
      region: "Lima",
      evaluacion: "Cancelación de Alerta de Tsunami",
      latitud: -13.0,
      longitud: -78.0,
    })
    vi.stubGlobal("fetch", mockFetchImpl({ eventos: [eventoCancelado] }))

    const user = userEvent.setup()
    render(<SismosCnatUnificadoPage />)
    await user.click(screen.getByLabelText("Ver tsunamis"))
    await waitFor(() => expect(screen.getByTestId("marker--13--78")).toBeInTheDocument())

    const evaluaciones = screen.getByText("Evaluaciones").nextElementSibling as HTMLElement
    expect(within(evaluaciones).getByText("ALERTA")).toBeInTheDocument()
    expect(within(evaluaciones).queryByText("Cancelada")).not.toBeInTheDocument()
  })
})
