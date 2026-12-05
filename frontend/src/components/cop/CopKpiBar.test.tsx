import { describe, it, expect, beforeEach } from "vitest"
import { render, screen } from "@testing-library/react"
import { CopKpiBar } from "./CopKpiBar"
import { useCopStore } from "../../store/useCopStore"
import type { CopKpiData } from "../../types/cop"

describe("CopKpiBar", () => {
  beforeEach(() => {
    useCopStore.setState({ kpis: null })
  })

  it("no renderiza nada cuando no hay kpis cargados", () => {
    const { container } = render(<CopKpiBar />)
    expect(container).toBeEmptyDOMElement()
  })

  it("renderiza las tarjetas de KPI con sus valores cuando el store tiene datos", () => {
    useCopStore.setState({
      kpis: {
        active_incidents: 5,
        critical_alerts: 2,
        new_events_last_hour: 3,
        affected_routes: 1,
        available_resources: 8,
        confirmed_incidents: 4,
        evaluating_incidents: 6,
        active_hotspots: 7,
      } as CopKpiData,
    })

    render(<CopKpiBar />)

    expect(screen.getByText("Incidentes activos")).toBeInTheDocument()
    expect(screen.getByText("5")).toBeInTheDocument()
    expect(screen.getByText("Alertas críticas")).toBeInTheDocument()
    expect(screen.getByText("2")).toBeInTheDocument()
    expect(screen.getByText("Zonas calientes")).toBeInTheDocument()
    expect(screen.getByText("7")).toBeInTheDocument()
  })

  it("muestra 0 para un KPI ausente en los datos del store", () => {
    useCopStore.setState({ kpis: { active_incidents: 5 } as CopKpiData })
    render(<CopKpiBar />)
    expect(screen.getByText("Alertas críticas")).toBeInTheDocument()
    const zeros = screen.getAllByText("0")
    expect(zeros.length).toBeGreaterThan(0)
  })
})
