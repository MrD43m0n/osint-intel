import { describe, it, expect } from "vitest"
import { render, screen } from "@testing-library/react"
import { CommandKpiCards } from "./CommandKpiCards"
import type { CopKpiData } from "../../types/cop"

const fullKpis: CopKpiData = {
  active_incidents: 5,
  critical_alerts: 2,
  new_events_last_hour: 3,
  affected_routes: 1,
  available_resources: 8,
  confirmed_incidents: 4,
  evaluating_incidents: 6,
  active_hotspots: 7,
}

describe("CommandKpiCards", () => {
  it("no renderiza nada cuando no hay kpis", () => {
    const { container } = render(<CommandKpiCards kpis={null} />)
    expect(container).toBeEmptyDOMElement()
  })

  it("renderiza las seis tarjetas con sus valores cuando hay kpis", () => {
    render(<CommandKpiCards kpis={fullKpis} />)

    expect(screen.getByText("Activos")).toBeInTheDocument()
    expect(screen.getByText("5")).toBeInTheDocument()
    expect(screen.getByText("Críticos")).toBeInTheDocument()
    expect(screen.getByText("2")).toBeInTheDocument()
    expect(screen.getByText("Hotspots")).toBeInTheDocument()
    expect(screen.getByText("7")).toBeInTheDocument()
    expect(screen.getByText("Disponibles")).toBeInTheDocument()
    expect(screen.getByText("8")).toBeInTheDocument()
    expect(screen.getByText("Rutas")).toBeInTheDocument()
    expect(screen.getByText("1")).toBeInTheDocument()
    expect(screen.getByText("Nuevos/1h")).toBeInTheDocument()
    expect(screen.getByText("3")).toBeInTheDocument()
  })

  it("muestra 0 para un KPI ausente en los datos", () => {
    render(<CommandKpiCards kpis={{ active_incidents: 5 } as CopKpiData} />)
    expect(screen.getByText("Críticos")).toBeInTheDocument()
    const zeros = screen.getAllByText("0")
    expect(zeros.length).toBeGreaterThan(0)
  })

  it("muestra '...' en cada tarjeta mientras loading es true, sin exponer los valores numéricos", () => {
    render(<CommandKpiCards kpis={fullKpis} loading />)

    const ellipses = screen.getAllByText("...")
    expect(ellipses).toHaveLength(6)
    expect(screen.queryByText("5")).not.toBeInTheDocument()
  })
})
