import { describe, it, expect, vi, beforeEach } from "vitest"
import { render, screen } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import { RecommendationsPanel } from "./RecommendationsPanel"
import { useCopStore } from "../../store/useCopStore"
import type { CopDecisionRecommendation, CopIncidentDetail } from "../../types/cop"

function buildIncident(overrides: Partial<CopIncidentDetail> = {}): CopIncidentDetail {
  return {
    id: "inc-1",
    incident_type: "sismo",
    title: "Incidente de prueba",
    status: "nuevo",
    severity: "alto",
    confidence: 0.8,
    source_system: "test",
    risk_score: 50,
    related_incident_ids: [],
    evidence_urls: [],
    tags: [],
    created_at: "2026-01-01T00:00:00Z",
    updated_at: "2026-01-01T00:00:00Z",
    updates: [],
    sources: [],
    evidence: [],
    ...overrides,
  }
}

function buildRecommendation(overrides: Partial<CopDecisionRecommendation> = {}): CopDecisionRecommendation {
  return {
    id: "rec-1",
    incident_id: "inc-1",
    trigger_type: "severity_increase",
    title: "Desplegar brigada",
    description: "Enviar una brigada a la zona afectada",
    priority: "media",
    is_applied: false,
    created_at: "2026-01-01T00:00:00Z",
    ...overrides,
  }
}

describe("RecommendationsPanel", () => {
  beforeEach(() => {
    useCopStore.setState({
      selectedIncident: null,
      recommendations: [],
      dismissRecommendation: useCopStore.getInitialState().dismissRecommendation,
    })
  })

  it("no renderiza nada cuando no hay incidente seleccionado", () => {
    useCopStore.setState({ selectedIncident: null, recommendations: [buildRecommendation()] })
    const { container } = render(<RecommendationsPanel />)
    expect(container).toBeEmptyDOMElement()
  })

  it("no renderiza nada cuando hay incidente seleccionado pero no hay recomendaciones", () => {
    useCopStore.setState({ selectedIncident: buildIncident(), recommendations: [] })
    const { container } = render(<RecommendationsPanel />)
    expect(container).toBeEmptyDOMElement()
  })

  it("renderiza las recomendaciones pendientes con su prioridad y conteo", () => {
    useCopStore.setState({
      selectedIncident: buildIncident(),
      recommendations: [
        buildRecommendation({ id: "rec-1", title: "Desplegar brigada", description: "Enviar una brigada a la zona afectada", priority: "alta", is_applied: false }),
        buildRecommendation({ id: "rec-2", title: "Notificar a bomberos", description: "Avisar al cuerpo de bomberos", priority: "baja", is_applied: true }),
      ],
    })

    render(<RecommendationsPanel />)

    expect(screen.getByText("Recomendaciones")).toBeInTheDocument()
    expect(screen.getByText("1 pendientes")).toBeInTheDocument()
    expect(screen.getByText("Desplegar brigada")).toBeInTheDocument()
    expect(screen.getByText("Notificar a bomberos")).toBeInTheDocument()
    expect(screen.getByText("Enviar una brigada a la zona afectada")).toBeInTheDocument()
    expect(screen.getByText("Avisar al cuerpo de bomberos")).toBeInTheDocument()
  })

  it("marca visualmente las recomendaciones ya aplicadas y no muestra el botón de descartar", () => {
    useCopStore.setState({
      selectedIncident: buildIncident(),
      recommendations: [buildRecommendation({ id: "rec-1", title: "Ya aplicada", is_applied: true })],
    })

    render(<RecommendationsPanel />)

    expect(screen.getByText("Ya aplicada")).toHaveClass("line-through")
    expect(screen.queryByLabelText("Descartar recomendación")).not.toBeInTheDocument()
  })

  it("al hacer click en descartar llama a dismissRecommendation con el id de la recomendación", async () => {
    const dismissRecommendation = vi.fn().mockResolvedValue(undefined)
    useCopStore.setState({
      selectedIncident: buildIncident(),
      recommendations: [buildRecommendation({ id: "rec-1", is_applied: false })],
      dismissRecommendation,
    })

    const user = userEvent.setup()
    render(<RecommendationsPanel />)

    await user.click(screen.getByLabelText("Descartar recomendación"))

    expect(dismissRecommendation).toHaveBeenCalledWith("rec-1")
  })
})
