import { describe, it, expect, beforeEach, vi } from "vitest"
import { render, screen, waitFor, fireEvent } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import { RiskAnalyticsPage } from "./RiskAnalyticsPage"
import { c2Service } from "../services/c2.service"
import { useRiskStore } from "../store/useRiskStore"

const initialState = {
  currentRisk: null,
  hotzones: [],
  campaigns: [],
  filters: { minRisk: 30, region: "", eventType: "", dateRange: "" },
  isLoading: false,
  error: null,
  lastUpdated: null,
}

function mockFetchOnce(response: { ok: boolean; json?: () => Promise<unknown> }) {
  const fetchMock = vi.fn().mockResolvedValue(response)
  vi.stubGlobal("fetch", fetchMock)
  return fetchMock
}

const sampleHotzones = [
  {
    lat: -12.05,
    lng: -77.05,
    region: "Lima",
    province: "Lima",
    district: "Miraflores",
    incident_count: 5,
    avg_risk_score: 72,
    max_severity: "alto",
    top_types: ["robo", "accidente"],
  },
  {
    lat: -16.4,
    lng: -71.5,
    incident_count: 2,
    avg_risk_score: 40,
    max_severity: "desconocido",
    top_types: [],
  },
]

const sampleCampaigns = [
  {
    id: "camp-1",
    campaign_risk: "high",
    coordinated_behavior_score: 88,
    event_ids: ["e1", "e2"],
    incident_ids: ["inc-1"],
    source_count: 4,
    reason: "Picos simultáneos de menciones",
    recommended_action: "Escalar a nivel 2",
    is_reviewed: false,
  },
  {
    id: "camp-2",
    campaign_risk: "low",
    coordinated_behavior_score: 20,
    event_ids: [],
    incident_ids: [],
    source_count: 1,
    is_reviewed: true,
  },
]

const sampleCurrentRisk = {
  incident_id: "inc-1",
  risk_score: 83.4,
  severity: "alto",
  confidence: 0.76,
  risk_summary: "Resumen del riesgo evaluado",
  recommendation: "Desplegar unidad de respuesta",
  components: {},
  signals: [
    {
      signal_name: "proximidad",
      score: 90,
      weight: 0.5,
      reason: "Cercano a zona crítica",
      evidence: ["ev-1", "ev-2"],
    },
    {
      signal_name: "historico",
      score: 60,
      weight: 0.3,
      reason: "Antecedentes en la zona",
      evidence: [],
    },
  ],
  updated_at: "2026-01-01T00:00:00Z",
}

describe("RiskAnalyticsPage", () => {
  beforeEach(() => {
    useRiskStore.setState({ ...initialState })
    vi.unstubAllGlobals()
    vi.restoreAllMocks()
  })

  it("al montar llama a fetchHotzones(minRisk) y fetchCampaigns() del store", () => {
    const fetchHotzonesSpy = vi.fn().mockResolvedValue(undefined)
    const fetchCampaignsSpy = vi.fn().mockResolvedValue(undefined)
    useRiskStore.setState({ fetchHotzones: fetchHotzonesSpy, fetchCampaigns: fetchCampaignsSpy })

    render(<RiskAnalyticsPage />)

    expect(fetchHotzonesSpy).toHaveBeenCalledWith(30)
    expect(fetchCampaignsSpy).toHaveBeenCalledTimes(1)
  })

  it("muestra el spinner cuando isLoading es true", () => {
    useRiskStore.setState({ isLoading: true })
    render(<RiskAnalyticsPage />)
    expect(screen.getByText("Analítica de Riesgo")).toBeInTheDocument()
  })

  it("muestra el mensaje de error cuando el store tiene un error", () => {
    useRiskStore.setState({ error: "No se pudo conectar con el backend" })
    render(<RiskAnalyticsPage />)
    expect(screen.getByText("No se pudo conectar con el backend")).toBeInTheDocument()
  })

  it("muestra el mensaje de 'sin zonas calientes' cuando la lista está vacía", () => {
    render(<RiskAnalyticsPage />)
    expect(screen.getByText("No se encontraron zonas calientes")).toBeInTheDocument()
  })

  it("renderiza las zonas calientes con región, fallback de coordenadas y tipos", () => {
    useRiskStore.setState({ hotzones: sampleHotzones as never })
    render(<RiskAnalyticsPage />)

    // "Lima" aparece tanto en el encabezado de la zona como en el selector de región
    // y en el valor de "Provincia", por eso se usa getAllByText.
    expect(screen.getAllByText("Lima").length).toBeGreaterThanOrEqual(2)
    // La segunda zona no tiene `region`, debe mostrar el fallback de coordenadas.
    expect(screen.getByText("-16.40, -71.50")).toBeInTheDocument()
    expect(screen.getByText("robo")).toBeInTheDocument()
    expect(screen.getByText("accidente")).toBeInTheDocument()
    // Severidad desconocida usa el fallback de STATUS_BADGE (label = valor original).
    expect(screen.getByText("desconocido")).toBeInTheDocument()
    // Provincia/distrito ausentes muestran "-"
    expect(screen.getAllByText("-").length).toBeGreaterThanOrEqual(2)
  })

  it("mueve el slider de riesgo mínimo y al hacer click en 'Actualizar' llama a fetchHotzones con el nuevo valor", async () => {
    const fetchHotzonesSpy = vi.fn().mockResolvedValue(undefined)
    useRiskStore.setState({ fetchHotzones: fetchHotzonesSpy })

    const user = userEvent.setup()
    render(<RiskAnalyticsPage />)
    fetchHotzonesSpy.mockClear()

    fireEvent.change(screen.getByLabelText("Riesgo mínimo"), { target: { value: "60" } })
    expect(screen.getByText("60")).toBeInTheDocument()

    await user.click(screen.getByText("Actualizar"))

    expect(fetchHotzonesSpy).toHaveBeenCalledWith(60)
  })

  it("permite cambiar el filtro de región mediante el selector", async () => {
    const user = userEvent.setup()
    render(<RiskAnalyticsPage />)

    await user.selectOptions(screen.getByLabelText("Filtrar por región"), "Cusco")

    expect(screen.getByLabelText("Filtrar por región")).toHaveValue("Cusco")
  })

  it("ejecuta la correlación, muestra el resultado y refresca las zonas calientes", async () => {
    const fetchHotzonesSpy = vi.fn().mockResolvedValue(undefined)
    useRiskStore.setState({ fetchHotzones: fetchHotzonesSpy })
    const fetchMock = mockFetchOnce({ ok: true, json: async () => ({ groups_created: 3 }) })

    const user = userEvent.setup()
    render(<RiskAnalyticsPage />)
    fetchHotzonesSpy.mockClear()

    await user.click(screen.getByText("Ejecutar Correlación"))

    await waitFor(() => expect(screen.getByText("3 grupos creados")).toBeInTheDocument())
    expect(fetchMock).toHaveBeenCalledWith(
      expect.stringContaining("/c2/correlation/run"),
      expect.objectContaining({ method: "POST" })
    )
    expect(fetchHotzonesSpy).toHaveBeenCalledTimes(1)
  })

  it("muestra un mensaje de error cuando la correlación responde con error HTTP", async () => {
    mockFetchOnce({ ok: false })

    const user = userEvent.setup()
    render(<RiskAnalyticsPage />)

    await user.click(screen.getByText("Ejecutar Correlación"))

    await waitFor(() => expect(screen.getByText("Error ejecutando correlación")).toBeInTheDocument())
  })

  it("muestra un mensaje de error de conexión cuando el fetch de correlación falla", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new Error("network down")))

    const user = userEvent.setup()
    render(<RiskAnalyticsPage />)

    await user.click(screen.getByText("Ejecutar Correlación"))

    await waitFor(() => expect(screen.getByText("Error de conexión")).toBeInTheDocument())
  })

  it("deshabilita el botón de correlación mientras está en ejecución", async () => {
    let resolveFetch: (value: unknown) => void = () => {}
    vi.stubGlobal(
      "fetch",
      vi.fn().mockReturnValue(
        new Promise((resolve) => {
          resolveFetch = resolve
        })
      )
    )

    const user = userEvent.setup()
    render(<RiskAnalyticsPage />)

    const button = screen.getByText("Ejecutar Correlación").closest("button")!
    await user.click(button)

    expect(button).toBeDisabled()

    resolveFetch({ ok: true, json: async () => ({ groups_created: 1 }) })
    await waitFor(() => expect(button).not.toBeDisabled())
  })

  it("cambia a la pestaña de campañas y muestra el mensaje de 'sin campañas' cuando la lista está vacía", async () => {
    const user = userEvent.setup()
    render(<RiskAnalyticsPage />)

    await user.click(screen.getByRole("tab", { name: "Campañas" }))

    expect(screen.getByText("No se detectaron campañas coordinadas")).toBeInTheDocument()
  })

  it("renderiza las campañas detectadas con su riesgo, razón, acción recomendada y estado de revisión", async () => {
    useRiskStore.setState({ campaigns: sampleCampaigns as never })

    const user = userEvent.setup()
    render(<RiskAnalyticsPage />)
    await user.click(screen.getByRole("tab", { name: "Campañas" }))

    expect(screen.getByText("Score: 88/100")).toBeInTheDocument()
    expect(screen.getByText("Picos simultáneos de menciones")).toBeInTheDocument()
    expect(screen.getByText("Escalar a nivel 2")).toBeInTheDocument()
    expect(screen.getByText("2 eventos")).toBeInTheDocument()
    expect(screen.getByText("1 incidentes")).toBeInTheDocument()
    expect(screen.getByText("Pendiente de revisión")).toBeInTheDocument()
    expect(screen.getByText("Consolidar")).toBeInTheDocument()
    expect(screen.getByText("Score: 20/100")).toBeInTheDocument()
  })

  it("al hacer click en 'Consolidar' llama al endpoint de merge, muestra una alerta y refresca las zonas calientes", async () => {
    const fetchHotzonesSpy = vi.fn().mockResolvedValue(undefined)
    useRiskStore.setState({ campaigns: sampleCampaigns as never, fetchHotzones: fetchHotzonesSpy })
    const fetchMock = mockFetchOnce({ ok: true, json: async () => ({ incident_id: "inc-99", title: "Incidente consolidado" }) })
    const alertSpy = vi.spyOn(window, "alert").mockImplementation(() => {})

    const user = userEvent.setup()
    render(<RiskAnalyticsPage />)
    await user.click(screen.getByRole("tab", { name: "Campañas" }))
    fetchHotzonesSpy.mockClear()

    await user.click(screen.getByText("Consolidar"))

    await waitFor(() => expect(alertSpy).toHaveBeenCalledWith("Incidente creado: Incidente consolidado"))
    expect(fetchMock).toHaveBeenCalledWith(
      expect.stringContaining("/c2/correlation/merge?group_id=camp-1"),
      expect.objectContaining({ method: "POST" })
    )
    expect(fetchHotzonesSpy).toHaveBeenCalledTimes(1)
  })

  it("cambia a la pestaña de evaluación de riesgo y el botón 'Evaluar' está deshabilitado sin ID", async () => {
    const user = userEvent.setup()
    render(<RiskAnalyticsPage />)

    await user.click(screen.getByRole("tab", { name: "Evaluar Riesgo" }))

    expect(screen.getByRole("button", { name: "Evaluar" })).toBeDisabled()
  })

  it("permite elegir el incidente por su título y lo evalúa", async () => {
    const evaluateRisk = vi.fn().mockResolvedValue(undefined)
    useRiskStore.setState({ evaluateRisk })
    vi.spyOn(c2Service, "listIncidents").mockResolvedValue({
      incidents: [{ id: "inc-7", title: "Bloqueo en Atocongo", status: "nuevo" }, { id: "inc-8", title: "Ya cerrado", status: "cerrado" }],
      total: 2, page: 1, page_size: 50 } as never)
    const user = userEvent.setup()
    render(<RiskAnalyticsPage />)
    await user.click(screen.getByRole("tab", { name: "Evaluar Riesgo" }))
    await screen.findByRole("option", { name: "Bloqueo en Atocongo" })
    expect(screen.queryByRole("option", { name: "Ya cerrado" })).toBeNull()
    await user.selectOptions(screen.getByLabelText("Elegir incidente"), "inc-7")
    await user.click(screen.getByRole("button", { name: "Evaluar" }))
    expect(evaluateRisk).toHaveBeenCalledWith("inc-7")
  })

  it("al escribir un ID y hacer click en 'Evaluar' llama a evaluateRisk con el ID sin espacios", async () => {
    const evaluateRiskSpy = vi.fn().mockResolvedValue(undefined)
    useRiskStore.setState({ evaluateRisk: evaluateRiskSpy })

    const user = userEvent.setup()
    render(<RiskAnalyticsPage />)
    await user.click(screen.getByRole("tab", { name: "Evaluar Riesgo" }))

    await user.type(screen.getByLabelText("ID del incidente a evaluar"), "  inc-123  ")
    await user.click(screen.getByRole("button", { name: "Evaluar" }))

    expect(evaluateRiskSpy).toHaveBeenCalledWith("inc-123")
  })

  it("muestra 'Evaluando...' en el botón cuando isLoading es true en la pestaña de evaluación", async () => {
    useRiskStore.setState({ isLoading: true })

    const user = userEvent.setup()
    render(<RiskAnalyticsPage />)
    await user.click(screen.getByRole("tab", { name: "Evaluar Riesgo" }))

    expect(screen.getByText("Evaluando...")).toBeInTheDocument()
  })

  it("renderiza el resultado de la evaluación de riesgo con sus señales, evidencia y recomendación", async () => {
    useRiskStore.setState({ currentRisk: sampleCurrentRisk as never })

    const user = userEvent.setup()
    render(<RiskAnalyticsPage />)
    await user.click(screen.getByRole("tab", { name: "Evaluar Riesgo" }))

    expect(screen.getByText("83.4")).toBeInTheDocument()
    expect(screen.getByText("76%")).toBeInTheDocument()
    expect(screen.getByText("2")).toBeInTheDocument()
    expect(screen.getByText("Resumen del riesgo evaluado")).toBeInTheDocument()
    expect(screen.getByText("Desplegar unidad de respuesta")).toBeInTheDocument()
    expect(screen.getByText("proximidad")).toBeInTheDocument()
    expect(screen.getByText("90.0 × 0.50")).toBeInTheDocument()
    expect(screen.getByText("Cercano a zona crítica")).toBeInTheDocument()
    expect(screen.getByText("ev-1")).toBeInTheDocument()
    expect(screen.getByText("ev-2")).toBeInTheDocument()
    // La segunda señal no tiene evidencia: no debe romper el render.
    expect(screen.getByText("historico")).toBeInTheDocument()
  })
})
