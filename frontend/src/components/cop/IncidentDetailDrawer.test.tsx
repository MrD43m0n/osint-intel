import { describe, it, expect, beforeEach, vi } from "vitest"
import { render, screen } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import { IncidentDetailDrawer } from "./IncidentDetailDrawer"
import { useCopStore } from "../../store/useCopStore"

const updateIncident = vi.fn()

function mostrar(severity: string) {
  useCopStore.setState({
    selectedIncident: { id: "inc-1", title: "Huaico", incident_type: "huaico", severity, status: "nuevo", risk_score: 0,
      confidence: 0.5, created_at: "2026-01-01T10:00:00" } as never,
    recommendations: [], updateIncident, fetchRecommendations: vi.fn(),
  })
  render(<IncidentDetailDrawer />)
}

beforeEach(() => vi.clearAllMocks())

describe("IncidentDetailDrawer: severidad", () => {
  it("cambia la severidad del incidente abierto", async () => {
    mostrar("medio")
    expect(screen.getByLabelText("Severidad")).toHaveValue("medio")
    await userEvent.selectOptions(screen.getByLabelText("Severidad"), "critico")
    expect(updateIncident).toHaveBeenCalledWith("inc-1", { severity: "critico" })
  })

  it("conserva un valor que no está en la lista en vez de mostrar otro", () => {
    mostrar("informativo")
    expect(screen.getByLabelText("Severidad")).toHaveValue("informativo")
  })
})
