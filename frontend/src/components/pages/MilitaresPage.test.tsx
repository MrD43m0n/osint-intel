import { describe, it, expect, beforeEach, vi } from "vitest"
import { render, screen, waitFor, within } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import { MilitaresPage } from "./MilitaresPage"
import { useAuthStore } from "../../store/useAuthStore"
import type { NoticiaMilitar, MilitaresResumen } from "../../types/militares"

// MilitaresPage no usa mapas (es una lista de noticias), por lo que no hace falta
// mockear react-leaflet aquí a diferencia de BomberosPage/SutranPage.

function buildNoticia(overrides: Partial<NoticiaMilitar>): NoticiaMilitar {
  return {
    id: "m0",
    titulo: "Noticia genérica",
    fuente_original: "Fuente genérica",
    rama_principal: "FAP",
    ramas: ["FAP"],
    descripcion: "desc",
    publicado: "2026-12-10T00:00:00Z",
    enlace: "https://example.com/noticia",
    valor: 10,
    ...overrides,
  }
}

const noticiaFap = buildNoticia({
  id: "m1",
  titulo: "Ejercicio aéreo conjunto de la FAP",
  fuente_original: "El Comercio",
  rama_principal: "FAP",
  ramas: ["FAP"],
  publicado: "2026-12-15T10:00:00Z",
  enlace: "https://example.com/fap",
  valor: 15,
})

const noticiaEjercito = buildNoticia({
  id: "m2",
  titulo: "Patrullaje fronterizo del Ejército",
  fuente_original: "RPP",
  rama_principal: "Ejército",
  ramas: ["Ejército", "CCFFAA"],
  publicado: "2026-12-14T08:00:00Z",
  enlace: "https://example.com/ejercito",
  valor: 60,
})

const noticiaMarina = buildNoticia({
  id: "m3",
  titulo: "Buque de la Marina zarpa a ejercicio naval",
  fuente_original: "Andina",
  rama_principal: "Marina",
  ramas: ["Marina"],
  publicado: "2026-12-13T06:00:00Z",
  enlace: "https://example.com/marina",
  valor: 120,
})

const resumenFull: MilitaresResumen = {
  FAP: { total: 1, alto_valor: 0 },
  "Ejército": { total: 1, alto_valor: 1 },
  "Marina": { total: 1, alto_valor: 1 },
  "Mindef": { total: 0, alto_valor: 0 },
  "CCFFAA": { total: 0, alto_valor: 0 },
}

/**
 * MilitaresPage hace dos fetch en paralelo (Promise.all): la lista de noticias en
 * `/militares/?...` y el resumen por rama en `/militares/resumen`. Este helper arma
 * un mock de `fetch` que responde según la URL, igual que el componente espera.
 */
/**
 * MilitaresPage dispara `Promise.all([fetch(noticias), fetch(resumen)])`: el literal del
 * arreglo invoca primero el fetch de noticias y luego el de resumen, así que la *última*
 * llamada registrada en el mock siempre es la de `/militares/resumen` (sin query string) y
 * nunca la de noticias con los parámetros de filtro. Por eso estas aserciones recorren todas
 * las llamadas en vez de usar `toHaveBeenLastCalledWith`.
 */
function expectSomeCallWith(fetchMock: ReturnType<typeof vi.fn>, substring: string) {
  return fetchMock.mock.calls.some(
    (call) => typeof call[0] === "string" && call[0].includes(substring)
  )
}

function mockFetchImpl(
  noticias: NoticiaMilitar[],
  resumen: MilitaresResumen,
  options: { noticiasOk?: boolean; resumenOk?: boolean } = {}
) {
  const { noticiasOk = true, resumenOk = true } = options
  return vi.fn((url: string) => {
    if (url.includes("/militares/resumen")) {
      return Promise.resolve({ ok: resumenOk, json: async () => resumen })
    }
    return Promise.resolve({ ok: noticiasOk, json: async () => ({ noticias }) })
  })
}

describe("MilitaresPage", () => {
  beforeEach(() => {
    useAuthStore.setState({ token: null, refreshToken: null, user: null })
    vi.unstubAllGlobals()
    vi.restoreAllMocks()
  })

  it("muestra 'Cargando noticias militares...' y '...' en el botón mientras se obtienen los datos", () => {
    vi.stubGlobal("fetch", vi.fn().mockReturnValue(new Promise(() => {})))

    render(<MilitaresPage />)

    expect(screen.getByText("Cargando noticias militares...")).toBeInTheDocument()
    expect(screen.getByText("...")).toBeInTheDocument()
  })

  it("renderiza las noticias obtenidas del backend con el contador total y el resumen por rama", async () => {
    vi.stubGlobal("fetch", mockFetchImpl([noticiaFap, noticiaEjercito, noticiaMarina], resumenFull))

    render(<MilitaresPage />)

    await waitFor(() => expect(screen.getByText("Ejercicio aéreo conjunto de la FAP")).toBeInTheDocument())
    expect(screen.getByText("3 noticias")).toBeInTheDocument()
    expect(screen.getByText("Patrullaje fronterizo del Ejército")).toBeInTheDocument()
    expect(screen.getByText("Buque de la Marina zarpa a ejercicio naval")).toBeInTheDocument()

    const resumenList = screen.getByText("Resumen por rama").nextElementSibling as HTMLElement
    const ejercitoRow = within(resumenList).getByText("Ejército").closest("div")!
    expect(within(ejercitoRow).getByText("1")).toBeInTheDocument()
    expect(within(ejercitoRow).getByText("(1)")).toBeInTheDocument()
    const mindefRow = within(resumenList).getByText("Mindef").closest("div")!
    expect(within(mindefRow).getByText("0")).toBeInTheDocument()
  })

  it("muestra 'No se encontraron noticias hoy' cuando no hay datos y no hay filtros aplicados", async () => {
    vi.stubGlobal("fetch", mockFetchImpl([], resumenFull))

    render(<MilitaresPage />)

    await waitFor(() => expect(screen.getByText("No se encontraron noticias hoy")).toBeInTheDocument())
    expect(screen.getByText("0 noticias")).toBeInTheDocument()
  })

  it("muestra el mensaje de filtros sin resultados cuando hay una búsqueda activa y no hay datos", async () => {
    vi.stubGlobal("fetch", mockFetchImpl([], resumenFull))

    const user = userEvent.setup()
    render(<MilitaresPage />)
    await waitFor(() => expect(screen.getByText("No se encontraron noticias hoy")).toBeInTheDocument())

    await user.type(screen.getByLabelText("Buscar noticias militares"), "fragata")

    await waitFor(() =>
      expect(screen.getByText("No se encontraron noticias con los filtros seleccionados")).toBeInTheDocument()
    )
  })

  it("deja la lista de noticias vacía sin lanzar excepción cuando la respuesta HTTP de noticias falla", async () => {
    vi.stubGlobal("fetch", mockFetchImpl([], resumenFull, { noticiasOk: false }))

    render(<MilitaresPage />)

    await waitFor(() => expect(screen.getByText("0 noticias")).toBeInTheDocument())
  })

  it("deja la lista de noticias vacía sin lanzar excepción cuando el fetch rechaza (error de red)", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new Error("network down")))

    render(<MilitaresPage />)

    await waitFor(() => expect(screen.getByText("0 noticias")).toBeInTheDocument())
  })

  it("al escribir en el buscador vuelve a solicitar los datos con el parámetro de búsqueda", async () => {
    const fetchMock = mockFetchImpl([noticiaFap], resumenFull)
    vi.stubGlobal("fetch", fetchMock)

    const user = userEvent.setup()
    render(<MilitaresPage />)
    await waitFor(() => expect(screen.getByText("Ejercicio aéreo conjunto de la FAP")).toBeInTheDocument())

    await user.type(screen.getByLabelText("Buscar noticias militares"), "fragata")

    await waitFor(() => expect(expectSomeCallWith(fetchMock, "busqueda=fragata")).toBe(true))
  })

  it("al cambiar las fechas desde/hasta vuelve a solicitar los datos con esos parámetros", async () => {
    const fetchMock = mockFetchImpl([], resumenFull)
    vi.stubGlobal("fetch", fetchMock)

    const user = userEvent.setup()
    render(<MilitaresPage />)
    await waitFor(() => expect(fetchMock).toHaveBeenCalled())

    await user.type(screen.getByLabelText("Fecha desde"), "2026-01-01")

    await waitFor(() => expect(expectSomeCallWith(fetchMock, "desde=2026-01-01")).toBe(true))

    await user.type(screen.getByLabelText("Fecha hasta"), "2026-01-31")

    await waitFor(() => expect(expectSomeCallWith(fetchMock, "hasta=2026-01-31")).toBe(true))
  })

  it("al seleccionar un valor mínimo vuelve a solicitar los datos con el parámetro valor_min", async () => {
    const fetchMock = mockFetchImpl([], resumenFull)
    vi.stubGlobal("fetch", fetchMock)

    const user = userEvent.setup()
    render(<MilitaresPage />)
    await waitFor(() => expect(fetchMock).toHaveBeenCalled())

    await user.selectOptions(screen.getByLabelText("Filtrar por valor mínimo"), "Valor: ≥ Alto")

    await waitFor(() => expect(expectSomeCallWith(fetchMock, "valor_min=50")).toBe(true))
  })

  it("al hacer click en una rama la usa como filtro (solicita con 'rama' y filtra la lista) y un segundo click la quita", async () => {
    const fetchMock = mockFetchImpl([noticiaFap, noticiaEjercito, noticiaMarina], resumenFull)
    vi.stubGlobal("fetch", fetchMock)

    const user = userEvent.setup()
    render(<MilitaresPage />)
    await waitFor(() => expect(screen.getByText("Ejercicio aéreo conjunto de la FAP")).toBeInTheDocument())

    const botonFap = screen.getByLabelText("Filtrar por FAP")
    expect(botonFap).toHaveAttribute("aria-pressed", "false")

    await user.click(botonFap)

    expect(botonFap).toHaveAttribute("aria-pressed", "true")
    await waitFor(() => expect(expectSomeCallWith(fetchMock, "rama=FAP")).toBe(true))
    await waitFor(() => expect(screen.queryByText("Patrullaje fronterizo del Ejército")).not.toBeInTheDocument())
    expect(screen.queryByText("Buque de la Marina zarpa a ejercicio naval")).not.toBeInTheDocument()
    expect(screen.getByText("Ejercicio aéreo conjunto de la FAP")).toBeInTheDocument()

    await user.click(botonFap)

    expect(botonFap).toHaveAttribute("aria-pressed", "false")
    await waitFor(() => expect(screen.getByText("Patrullaje fronterizo del Ejército")).toBeInTheDocument())
    expect(screen.getByText("Buque de la Marina zarpa a ejercicio naval")).toBeInTheDocument()
  })

  it("al cambiar el orden a 'Mayor valor' reordena la lista de mayor a menor valor", async () => {
    vi.stubGlobal("fetch", mockFetchImpl([noticiaFap, noticiaEjercito, noticiaMarina], resumenFull))

    const user = userEvent.setup()
    render(<MilitaresPage />)
    await waitFor(() => expect(screen.getByText("Ejercicio aéreo conjunto de la FAP")).toBeInTheDocument())

    let headings = screen.getAllByRole("heading", { level: 3 })
    expect(headings.map((h) => h.textContent)).toEqual([
      "Ejercicio aéreo conjunto de la FAP",
      "Patrullaje fronterizo del Ejército",
      "Buque de la Marina zarpa a ejercicio naval",
    ])

    await user.selectOptions(screen.getByLabelText("Ordenar por"), "Mayor valor")

    await waitFor(() => {
      headings = screen.getAllByRole("heading", { level: 3 })
      expect(headings.map((h) => h.textContent)).toEqual([
        "Buque de la Marina zarpa a ejercicio naval",
        "Patrullaje fronterizo del Ejército",
        "Ejercicio aéreo conjunto de la FAP",
      ])
    })
  })

  it("al hacer click en 'Actualizar' vuelve a solicitar los datos", async () => {
    const fetchMock = mockFetchImpl([noticiaFap], resumenFull)
    vi.stubGlobal("fetch", fetchMock)

    const user = userEvent.setup()
    render(<MilitaresPage />)
    await waitFor(() => expect(fetchMock).toHaveBeenCalledTimes(2))

    await user.click(screen.getByText("Actualizar"))

    await waitFor(() => expect(fetchMock).toHaveBeenCalledTimes(4))
  })

  it("al hacer click en una noticia la selecciona y muestra el panel de detalle, y un segundo click la deselecciona", async () => {
    vi.stubGlobal("fetch", mockFetchImpl([noticiaFap, noticiaEjercito], resumenFull))

    const user = userEvent.setup()
    render(<MilitaresPage />)
    await waitFor(() => expect(screen.getByText("Ejercicio aéreo conjunto de la FAP")).toBeInTheDocument())

    expect(screen.queryByText("Noticia seleccionada")).not.toBeInTheDocument()

    // Tras seleccionar, el título se repite en la lista y en el panel de detalle;
    // se usa getAllByText y se hace click siempre sobre la primera coincidencia
    // (la de la lista) para no depender de cuál de las dos aparece primero en el DOM.
    await user.click(screen.getAllByText("Patrullaje fronterizo del Ejército")[0])

    const panel = screen.getByText("Noticia seleccionada").closest("div")!
    expect(within(panel).getByText("Patrullaje fronterizo del Ejército")).toBeInTheDocument()
    expect(within(panel).getByText("RPP")).toBeInTheDocument()
    expect(within(panel).getByText("CCFFAA")).toBeInTheDocument()

    await user.click(screen.getAllByText("Patrullaje fronterizo del Ejército")[0])

    expect(screen.queryByText("Noticia seleccionada")).not.toBeInTheDocument()
  })

  it("el enlace 'Abrir' detiene la propagación del click y no selecciona la noticia", async () => {
    vi.stubGlobal("fetch", mockFetchImpl([noticiaFap], resumenFull))

    const user = userEvent.setup()
    render(<MilitaresPage />)
    await waitFor(() => expect(screen.getByText("Ejercicio aéreo conjunto de la FAP")).toBeInTheDocument())

    const link = screen.getByText("Abrir")
    expect(link.closest("a")).toHaveAttribute("href", "https://example.com/fap")
    await user.click(link)

    expect(screen.queryByText("Noticia seleccionada")).not.toBeInTheDocument()
  })

  it("pide la lista con limit y \"Cargar más\" sube el límite (PR-33)", async () => {
    const pagina = Array.from({ length: 50 }, (_, i) => buildNoticia({ id: `p${i}`, titulo: `Noticia ${i}` }))
    const fetchMock = mockFetchImpl(pagina, resumenFull)
    vi.stubGlobal("fetch", fetchMock)
    const user = userEvent.setup()

    render(<MilitaresPage />)

    await waitFor(() => expect(screen.getByText("Noticia 0")).toBeInTheDocument())
    expect(expectSomeCallWith(fetchMock, "limit=50")).toBe(true)

    await user.click(screen.getByRole("button", { name: "Cargar más" }))

    await waitFor(() => expect(expectSomeCallWith(fetchMock, "limit=100")).toBe(true))
  })
})
