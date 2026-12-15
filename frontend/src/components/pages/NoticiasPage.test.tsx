import { describe, it, expect, beforeEach, vi } from "vitest"
import { render, screen, waitFor, within } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import { NoticiasPage } from "./NoticiasPage"
import { api } from "../../utils/api"
import type { Noticia } from "../../types/noticias"

// NoticiasPage no usa `fetch` global directamente (a diferencia de BomberosPage/SutranPage):
// llama a `api.get` del cliente HTTP compartido (`utils/api.ts`), así que mockeamos ese
// módulo en vez de stubear `fetch`, siguiendo el mismo patrón que los tests de servicios
// (p. ej. `risk.service.test.ts`).
vi.mock("../../utils/api", () => ({
  api: { get: vi.fn() },
}))

const noticiaCritica: Noticia = {
  id: "1",
  titulo: "Terremoto de magnitud 6.5 sacude Lima",
  fuente: "El Comercio",
  descripcion: "Un sismo de gran magnitud...",
  publicado: "2026-01-03T10:00:00Z",
  enlace: "https://example.com/1",
  valor: 120,
  etiquetas: ["sismo", "emergencia"],
}

const noticiaAlta: Noticia = {
  id: "2",
  titulo: "Marcha multitudinaria en el centro de Lima",
  fuente: "RPP",
  descripcion: "Manifestantes se congregaron...",
  publicado: "2026-01-02T08:00:00Z",
  enlace: "https://example.com/2",
  valor: 60,
  etiquetas: ["protesta"],
}

const noticiaBaja: Noticia = {
  id: "3",
  titulo: "Congreso aprueba nueva ley de tránsito",
  fuente: "El Comercio",
  descripcion: "La norma entrará en vigencia...",
  publicado: "2026-01-01T09:00:00Z",
  enlace: "https://example.com/3",
  valor: 5,
  etiquetas: [],
}

const sampleNoticias = [noticiaCritica, noticiaAlta, noticiaBaja]
const sampleFuentes = ["El Comercio", "RPP"]

/** Configura la respuesta por defecto de `api.get` distinguiendo el endpoint de
 * `/noticias/fuentes` del de `/noticias/` (con o sin query string) según el path recibido. */
function mockApi(noticias: Noticia[] = sampleNoticias, fuentes: string[] = sampleFuentes) {
  vi.mocked(api.get).mockImplementation(async (path: string) => {
    if (path.includes("/fuentes")) return { fuentes }
    return { noticias }
  })
}

describe("NoticiasPage", () => {
  beforeEach(() => {
    vi.restoreAllMocks()
    vi.mocked(api.get).mockReset()
  })

  it("muestra 'Cargando noticias...' mientras se obtienen los datos", () => {
    vi.mocked(api.get).mockReturnValue(new Promise(() => {}))

    render(<NoticiasPage />)

    expect(screen.getByText("Cargando noticias...")).toBeInTheDocument()
    expect(screen.getByText("...")).toBeInTheDocument()
  })

  it("renderiza las noticias obtenidas del backend con sus estadísticas", async () => {
    mockApi()

    render(<NoticiasPage />)

    await waitFor(() => expect(screen.getByText("Terremoto de magnitud 6.5 sacude Lima")).toBeInTheDocument())
    expect(screen.getByText("Marcha multitudinaria en el centro de Lima")).toBeInTheDocument()
    expect(screen.getByText("Congreso aprueba nueva ley de tránsito")).toBeInTheDocument()
    expect(screen.getByText("3 noticias")).toBeInTheDocument()
    expect(screen.getByText("1 críticas")).toBeInTheDocument()
    expect(screen.getByText("1 alto valor")).toBeInTheDocument()
  })

  it("muestra el mensaje de 'no se encontraron noticias hoy' cuando no hay datos ni filtros", async () => {
    mockApi([], [])

    render(<NoticiasPage />)

    await waitFor(() => expect(screen.getByText("No se encontraron noticias hoy")).toBeInTheDocument())
  })

  it("muestra el error devuelto por el backend y permite descartarlo", async () => {
    vi.mocked(api.get).mockImplementation(async (path: string) => {
      if (path.includes("/fuentes")) return { fuentes: sampleFuentes }
      throw { detail: "Error simulado al cargar noticias" }
    })

    const user = userEvent.setup()
    render(<NoticiasPage />)

    await waitFor(() => expect(screen.getByText("Error simulado al cargar noticias")).toBeInTheDocument())

    await user.click(screen.getByLabelText("Descartar error"))

    expect(screen.queryByText("Error simulado al cargar noticias")).not.toBeInTheDocument()
  })

  it("muestra un mensaje de error genérico cuando el rechazo no trae 'detail'", async () => {
    vi.mocked(api.get).mockImplementation(async (path: string) => {
      if (path.includes("/fuentes")) return { fuentes: sampleFuentes }
      throw new Error("network down")
    })

    render(<NoticiasPage />)

    await waitFor(() => expect(screen.getByText("Error al cargar noticias")).toBeInTheDocument())
  })

  it("al escribir en el buscador vuelve a solicitar los datos con el parámetro de búsqueda", async () => {
    mockApi()

    const user = userEvent.setup()
    render(<NoticiasPage />)
    await waitFor(() => expect(api.get).toHaveBeenCalledTimes(2))

    await user.type(screen.getByLabelText("Buscar noticias"), "sismo")

    await waitFor(() =>
      expect(api.get).toHaveBeenCalledWith(expect.stringContaining("busqueda=sismo"))
    )
  })

  it("al filtrar por fuente vuelve a solicitar los datos con esa fuente", async () => {
    mockApi()

    const user = userEvent.setup()
    render(<NoticiasPage />)
    await waitFor(() => expect(screen.getByText("Terremoto de magnitud 6.5 sacude Lima")).toBeInTheDocument())

    await user.selectOptions(screen.getByLabelText("Filtrar por fuente"), "RPP")

    await waitFor(() =>
      expect(api.get).toHaveBeenCalledWith(expect.stringContaining("fuente=RPP"))
    )
  })

  it("al filtrar por valor mínimo vuelve a solicitar los datos con valor_min", async () => {
    mockApi()

    const user = userEvent.setup()
    render(<NoticiasPage />)
    await waitFor(() => expect(screen.getByText("Terremoto de magnitud 6.5 sacude Lima")).toBeInTheDocument())

    await user.selectOptions(screen.getByLabelText("Filtrar por valor mínimo"), "100")

    await waitFor(() =>
      expect(api.get).toHaveBeenCalledWith(expect.stringContaining("valor_min=100"))
    )
  })

  it("al cambiar las fechas desde/hasta vuelve a solicitar los datos con esos parámetros", async () => {
    mockApi()

    const user = userEvent.setup()
    render(<NoticiasPage />)
    await waitFor(() => expect(screen.getByText("Terremoto de magnitud 6.5 sacude Lima")).toBeInTheDocument())

    await user.type(screen.getByLabelText("Fecha desde"), "2026-01-01")

    await waitFor(() =>
      expect(api.get).toHaveBeenCalledWith(expect.stringContaining("desde=2026-01-01"))
    )

    await user.type(screen.getByLabelText("Fecha hasta"), "2026-01-31")

    await waitFor(() =>
      expect(api.get).toHaveBeenCalledWith(expect.stringContaining("hasta=2026-01-31"))
    )
  })

  it("al hacer click en 'Actualizar' vuelve a solicitar los datos", async () => {
    mockApi()

    const user = userEvent.setup()
    render(<NoticiasPage />)
    await waitFor(() => expect(api.get).toHaveBeenCalledTimes(2))

    await user.click(screen.getByText("Actualizar"))

    await waitFor(() => expect(api.get).toHaveBeenCalledTimes(4))
  })

  it("ordena por 'Mayor valor' colocando primero la noticia con más puntos", async () => {
    mockApi()

    const user = userEvent.setup()
    render(<NoticiasPage />)
    await waitFor(() => expect(screen.getByText("Terremoto de magnitud 6.5 sacude Lima")).toBeInTheDocument())

    await user.selectOptions(screen.getByLabelText("Ordenar por"), "valor")

    const headings = screen.getAllByRole("heading", { level: 3 })
    expect(headings[0]).toHaveTextContent("Terremoto de magnitud 6.5 sacude Lima")
    expect(headings[1]).toHaveTextContent("Marcha multitudinaria en el centro de Lima")
    expect(headings[2]).toHaveTextContent("Congreso aprueba nueva ley de tránsito")
  })

  it("al hacer click en una noticia la selecciona y muestra el panel de detalle, y vuelve a hacer click para deseleccionarla", async () => {
    mockApi()

    const user = userEvent.setup()
    render(<NoticiasPage />)
    await waitFor(() => expect(screen.getByText("Terremoto de magnitud 6.5 sacude Lima")).toBeInTheDocument())

    // El título se repite en la tarjeta de la lista (<h3>) y, tras seleccionarla, también
    // en el panel de detalle (<p>); se acota el click al encabezado de la tarjeta para no
    // ambigüar con `getByText`.
    const heading = screen.getByRole("heading", { level: 3, name: "Terremoto de magnitud 6.5 sacude Lima" })
    await user.click(heading)

    const panel = screen.getByText("Noticia seleccionada").closest("div")!
    expect(within(panel).getByText("Crítico (120 pts)")).toBeInTheDocument()
    expect(within(panel).getByText("sismo")).toBeInTheDocument()
    expect(within(panel).getByText("emergencia")).toBeInTheDocument()

    await user.click(heading)

    expect(screen.queryByText("Noticia seleccionada")).not.toBeInTheDocument()
  })

  it("renderiza las categorías (etiquetas) únicas de todas las noticias", async () => {
    mockApi()

    render(<NoticiasPage />)
    await waitFor(() => expect(screen.getByText("Terremoto de magnitud 6.5 sacude Lima")).toBeInTheDocument())

    const categorias = screen.getByText("Categorías").closest("div")!
    expect(within(categorias).getByText("sismo")).toBeInTheDocument()
    expect(within(categorias).getByText("emergencia")).toBeInTheDocument()
    expect(within(categorias).getByText("protesta")).toBeInTheDocument()
  })
})
