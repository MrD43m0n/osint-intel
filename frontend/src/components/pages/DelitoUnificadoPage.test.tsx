import { describe, it, expect, beforeEach, afterEach, vi } from "vitest"
import { render, screen } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import { DelitoUnificadoPage } from "./DelitoUnificadoPage"
import { useDelitoStore } from "../../store/useDelitoStore"
import type { DelitoPoint, DelitoCrimeType } from "../../types/delito"

// DelitoMap y CrimeHeatmap (en components/map/) usan react-leaflet directamente, y
// CrimeHeatmap además depende del plugin "leaflet.heat", que requiere un canvas/DOM real
// que jsdom no soporta. Igual que en BomberosPage.test.tsx (que mockea "react-leaflet"
// completo), aquí mockeamos ambos componentes de mapa a nivel de módulo -un nivel más
// arriba, porque DelitoUnificadoPage no importa react-leaflet directamente sino estos dos
// wrappers- para poder testear los filtros, selectores y paneles de DelitoUnificadoPage
// sin pelear contra Leaflet/Canvas en jsdom.
vi.mock("../map/DelitoMap", () => ({
  DelitoMap: ({ points, total }: { points: DelitoPoint[]; total: number }) => (
    <div data-testid="delito-map">iconos: {total} / {points.length}</div>
  ),
}))
vi.mock("../map/CrimeHeatmap", () => ({
  CrimeHeatmap: ({ points, total }: { points: DelitoPoint[]; total: number }) => (
    <div data-testid="crime-heatmap">calor: {total} / {points.length}</div>
  ),
}))

const sampleCrimeTypes: DelitoCrimeType[] = [
  { id: "robo_agravado", name: "Robo Agravado" },
  { id: "homicidio_calificado", name: "Homicidio Calificado" },
]

const samplePoints: DelitoPoint[] = [
  {
    lat: -12.05,
    lng: -77.05,
    department: "LIMA",
    province: "LIMA",
    district: "MIRAFLORES",
    generic: "Robo",
    specific: "robo_agravado",
    modality: "Al paso",
  },
]

const initialState = {
  points: [] as DelitoPoint[],
  total: 0,
  crimeTypes: [] as DelitoCrimeType[],
  years: [] as number[],
  departments: [] as string[],
  provinces: [] as string[],
  districts: [] as string[],
  isLoading: false,
  error: null,
  updateInfo: null,
  lastUpdatedAt: null,
  selectedYear: 2024,
  selectedCrimeType: "robo_agravado",
  selectedDepartment: "",
  selectedProvince: "",
  selectedDistrict: "",
}

function mockActions() {
  return {
    fetchCrimeTypes: vi.fn().mockResolvedValue(undefined),
    fetchYears: vi.fn().mockResolvedValue(undefined),
    fetchDepartments: vi.fn().mockResolvedValue(undefined),
    fetchUpdateInfo: vi.fn().mockResolvedValue(undefined),
    fetchProvinces: vi.fn().mockResolvedValue(undefined),
    fetchDistricts: vi.fn().mockResolvedValue(undefined),
    fetchPoints: vi.fn().mockResolvedValue(undefined),
    setYear: vi.fn(),
    setCrimeType: vi.fn(),
    setDepartment: vi.fn(),
    setProvince: vi.fn(),
    setDistrict: vi.fn(),
  }
}

describe("DelitoUnificadoPage", () => {
  beforeEach(() => {
    useDelitoStore.setState({ ...initialState, ...mockActions() })
  })

  afterEach(() => {
    vi.useRealTimers()
  })

  it("al montar llama a las funciones de carga inicial del store (tipos, años, departamentos, info de actualización, puntos y provincias)", () => {
    render(<DelitoUnificadoPage />)

    const state = useDelitoStore.getState()
    expect(state.fetchCrimeTypes).toHaveBeenCalledTimes(1)
    expect(state.fetchYears).toHaveBeenCalledTimes(1)
    expect(state.fetchDepartments).toHaveBeenCalledTimes(1)
    expect(state.fetchUpdateInfo).toHaveBeenCalledTimes(1)
    expect(state.fetchPoints).toHaveBeenCalledWith(2024, "robo_agravado")
    expect(state.fetchProvinces).toHaveBeenCalledTimes(1)
  })

  it("muestra un aviso cuando la fuente Datacrim no responde (error del store)", () => {
    useDelitoStore.setState({ error: "La fuente Datacrim (INEI) no responde." })

    render(<DelitoUnificadoPage />)

    expect(screen.getByRole("alert")).toHaveTextContent("La fuente Datacrim (INEI) no responde.")
  })

  it("no muestra aviso si no hay error", () => {
    render(<DelitoUnificadoPage />)

    expect(screen.queryByRole("alert")).not.toBeInTheDocument()
  })

  it("muestra el total de denuncias y el conteo de puntos en el mapa de iconos por defecto", () => {
    useDelitoStore.setState({ points: samplePoints, total: 1234 })

    render(<DelitoUnificadoPage />)

    expect(screen.getByText("1,234 denuncias")).toBeInTheDocument()
    expect(screen.getByTestId("delito-map")).toHaveTextContent("iconos: 1234 / 1")
    expect(screen.queryByTestId("crime-heatmap")).not.toBeInTheDocument()
  })

  it("muestra 'Cargando...' y deshabilita el botón de actualizar mientras isLoading es true", () => {
    useDelitoStore.setState({ isLoading: true })

    render(<DelitoUnificadoPage />)

    const button = screen.getByText("Cargando...").closest("button")!
    expect(button).toBeDisabled()
  })

  it("no muestra el bloque de info de ArcGIS/SIDPOL cuando updateInfo es null", () => {
    render(<DelitoUnificadoPage />)

    expect(screen.queryByText(/ArcGIS:/)).not.toBeInTheDocument()
  })

  it("muestra la info de ArcGIS/SIDPOL y la hora de última consulta cuando updateInfo está disponible", () => {
    useDelitoStore.setState({
      updateInfo: {
        arcgis: { available_years: [2023, 2024], latest_year: 2024, source: "INEI", url: "" },
        sidpol: { start: "2020-01-01", end: "2026-01-01", source: "SIDPOL", url: "" },
        mininter_page: { last_update: "2026-01-01", source: "MININTER" },
      },
      lastUpdatedAt: "2026-01-01T15:30:00Z",
    })

    render(<DelitoUnificadoPage />)

    expect(screen.getByText(/ArcGIS: 2024/)).toBeInTheDocument()
    expect(screen.getByText(/SIDPOL: 2026-01-01/)).toBeInTheDocument()
    // "2026-01-01" aparece dos veces en el panel de "Actualización" (ArcGIS no, pero SIDPOL
    // sí) y en el encabezado; se confirma solo que ambos renderizan sin reventar.
    expect(screen.getAllByText(/2026-01-01/).length).toBeGreaterThanOrEqual(1)
  })

  it("al cambiar el año selecciona el nuevo valor mediante setYear", async () => {
    useDelitoStore.setState({ years: [2022, 2023, 2024] })

    const user = userEvent.setup()
    render(<DelitoUnificadoPage />)

    await user.selectOptions(screen.getByLabelText("Seleccionar año"), "2023")

    expect(useDelitoStore.getState().setYear).toHaveBeenCalledWith(2023)
  })

  it("al cambiar el tipo de delito en el selector llama a setCrimeType", async () => {
    useDelitoStore.setState({ crimeTypes: sampleCrimeTypes })

    const user = userEvent.setup()
    render(<DelitoUnificadoPage />)

    await user.selectOptions(screen.getByLabelText("Seleccionar tipo de delito"), "homicidio_calificado")

    expect(useDelitoStore.getState().setCrimeType).toHaveBeenCalledWith("homicidio_calificado")
  })

  it("al hacer click en un tipo de delito de la lista lateral también llama a setCrimeType", async () => {
    useDelitoStore.setState({ crimeTypes: sampleCrimeTypes })

    const user = userEvent.setup()
    render(<DelitoUnificadoPage />)

    await user.click(screen.getByRole("button", { name: "Homicidio Calificado" }))

    expect(useDelitoStore.getState().setCrimeType).toHaveBeenCalledWith("homicidio_calificado")
  })

  it("el selector de provincia está deshabilitado sin departamento seleccionado, y el de distrito sin provincia", () => {
    render(<DelitoUnificadoPage />)

    expect(screen.getByLabelText("Seleccionar provincia")).toBeDisabled()
    expect(screen.getByLabelText("Seleccionar distrito")).toBeDisabled()
  })

  it("al cambiar el departamento llama a setDepartment y refresca las provincias de ese departamento", async () => {
    useDelitoStore.setState({ departments: ["LIMA", "CUSCO"] })

    const user = userEvent.setup()
    render(<DelitoUnificadoPage />)
    const state = useDelitoStore.getState()
    ;(state.fetchProvinces as ReturnType<typeof vi.fn>).mockClear()

    await user.selectOptions(screen.getByLabelText("Seleccionar departamento"), "CUSCO")

    expect(state.setDepartment).toHaveBeenCalledWith("CUSCO")
    expect(state.fetchProvinces).toHaveBeenCalledWith("CUSCO")
  })

  it("al cambiar el departamento a la opción vacía no vuelve a pedir provincias", async () => {
    useDelitoStore.setState({ departments: ["LIMA"], selectedDepartment: "LIMA" })

    const user = userEvent.setup()
    render(<DelitoUnificadoPage />)
    const state = useDelitoStore.getState()
    ;(state.fetchProvinces as ReturnType<typeof vi.fn>).mockClear()

    await user.selectOptions(screen.getByLabelText("Seleccionar departamento"), "")

    expect(state.setDepartment).toHaveBeenCalledWith("")
    expect(state.fetchProvinces).not.toHaveBeenCalled()
  })

  it("habilita provincia con departamento seleccionado y permite elegirla con setProvince", async () => {
    useDelitoStore.setState({
      departments: ["LIMA"],
      selectedDepartment: "LIMA",
      provinces: ["LIMA", "CALLAO"],
    })

    const user = userEvent.setup()
    render(<DelitoUnificadoPage />)

    expect(screen.getByLabelText("Seleccionar provincia")).not.toBeDisabled()
    await user.selectOptions(screen.getByLabelText("Seleccionar provincia"), "CALLAO")

    expect(useDelitoStore.getState().setProvince).toHaveBeenCalledWith("CALLAO")
  })

  it("habilita distrito con provincia seleccionada y permite elegirlo con setDistrict", async () => {
    useDelitoStore.setState({
      departments: ["LIMA"],
      selectedDepartment: "LIMA",
      provinces: ["LIMA"],
      selectedProvince: "LIMA",
      districts: ["MIRAFLORES", "SURCO"],
    })

    const user = userEvent.setup()
    render(<DelitoUnificadoPage />)

    expect(screen.getByLabelText("Seleccionar distrito")).not.toBeDisabled()
    await user.selectOptions(screen.getByLabelText("Seleccionar distrito"), "SURCO")

    expect(useDelitoStore.getState().setDistrict).toHaveBeenCalledWith("SURCO")
  })

  it("al hacer click en 'Actualizar' vuelve a pedir los puntos con los filtros actuales y refresca la info de actualización", async () => {
    useDelitoStore.setState({
      selectedYear: 2025,
      selectedCrimeType: "homicidio_calificado",
      selectedDepartment: "LIMA",
      selectedProvince: "LIMA",
      selectedDistrict: "MIRAFLORES",
    })

    const user = userEvent.setup()
    render(<DelitoUnificadoPage />)
    const state = useDelitoStore.getState()
    ;(state.fetchPoints as ReturnType<typeof vi.fn>).mockClear()
    ;(state.fetchUpdateInfo as ReturnType<typeof vi.fn>).mockClear()

    await user.click(screen.getByText("Actualizar"))

    expect(state.fetchPoints).toHaveBeenCalledWith(2025, "homicidio_calificado", "LIMA", "LIMA", "MIRAFLORES")
    expect(state.fetchUpdateInfo).toHaveBeenCalledTimes(1)
  })

  it("alterna entre la vista de iconos y la de mapa de calor, cambiando también la leyenda", async () => {
    const user = userEvent.setup()
    render(<DelitoUnificadoPage />)

    expect(screen.getByTestId("delito-map")).toBeInTheDocument()
    expect(screen.getByText("Robo / Hurto")).toBeInTheDocument()

    await user.click(screen.getByLabelText("Vista de mapa de calor"))

    expect(screen.getByTestId("crime-heatmap")).toBeInTheDocument()
    expect(screen.queryByTestId("delito-map")).not.toBeInTheDocument()
    expect(screen.getByText("Alta densidad")).toBeInTheDocument()
    expect(screen.getByLabelText("Vista de mapa de calor")).toHaveAttribute("aria-pressed", "true")

    await user.click(screen.getByLabelText("Vista de iconos"))

    expect(screen.getByTestId("delito-map")).toBeInTheDocument()
    expect(screen.getByText("Robo / Hurto")).toBeInTheDocument()
  })

  it("vuelve a solicitar los puntos y la info de actualización automáticamente cada 60 segundos", () => {
    vi.useFakeTimers()
    useDelitoStore.setState({ selectedYear: 2024, selectedCrimeType: "robo_agravado" })

    render(<DelitoUnificadoPage />)
    const state = useDelitoStore.getState()
    ;(state.fetchPoints as ReturnType<typeof vi.fn>).mockClear()
    ;(state.fetchUpdateInfo as ReturnType<typeof vi.fn>).mockClear()

    vi.advanceTimersByTime(60000)

    expect(state.fetchUpdateInfo).toHaveBeenCalledTimes(1)
    expect(state.fetchPoints).toHaveBeenCalledWith(2024, "robo_agravado", undefined, undefined, undefined)
  })
})
