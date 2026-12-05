import { describe, it, expect, vi, beforeEach } from "vitest"
import { render, screen, waitFor } from "@testing-library/react"
import { DecisionLogPanel } from "./DecisionLogPanel"
import { c2Service } from "../../services/c2.service"

vi.mock("../../services/c2.service", () => ({
  c2Service: {
    getDecisions: vi.fn(),
  },
}))

describe("DecisionLogPanel", () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it("al montar pide el registro de decisiones del incidente indicado", async () => {
    vi.mocked(c2Service.getDecisions).mockResolvedValue([])
    render(<DecisionLogPanel incidentId="inc-1" />)

    await waitFor(() => {
      expect(c2Service.getDecisions).toHaveBeenCalledWith("inc-1")
    })
  })

  it("muestra el mensaje vacío cuando no hay decisiones registradas", async () => {
    vi.mocked(c2Service.getDecisions).mockResolvedValue([])
    render(<DecisionLogPanel incidentId="inc-1" />)

    await waitFor(() => {
      expect(screen.getByText("Sin registro de decisiones")).toBeInTheDocument()
    })
  })

  it("renderiza cada entrada del log con su tipo, título y operador", async () => {
    vi.mocked(c2Service.getDecisions).mockResolvedValue([
      {
        id: "d1",
        incident_id: "inc-1",
        decision_type: "escalation",
        title: "Se escaló el incidente",
        description: "Por aumento de severidad",
        created_at: "2026-01-01T10:00:00Z",
        operator: "analista1",
        risk_score_before: 40,
        risk_score_after: 80,
        result: "ok",
      },
    ])

    render(<DecisionLogPanel incidentId="inc-1" />)

    await waitFor(() => {
      expect(screen.getByText("escalation")).toBeInTheDocument()
    })
    expect(screen.getByText("Se escaló el incidente")).toBeInTheDocument()
    expect(screen.getByText("Por aumento de severidad")).toBeInTheDocument()
    expect(screen.getByText("Por: analista1")).toBeInTheDocument()
    expect(screen.getByText("Riesgo: 40 → 80")).toBeInTheDocument()
  })

  it("vuelve a pedir el log cuando cambia el incidentId", async () => {
    vi.mocked(c2Service.getDecisions).mockResolvedValue([])
    const { rerender } = render(<DecisionLogPanel incidentId="inc-1" />)
    await waitFor(() => expect(c2Service.getDecisions).toHaveBeenCalledWith("inc-1"))

    rerender(<DecisionLogPanel incidentId="inc-2" />)
    await waitFor(() => expect(c2Service.getDecisions).toHaveBeenCalledWith("inc-2"))
  })
})
