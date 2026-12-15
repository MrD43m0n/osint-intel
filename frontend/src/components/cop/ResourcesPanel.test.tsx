import { describe, it, expect, beforeEach } from "vitest"
import { render, screen } from "@testing-library/react"
import { ResourcesPanel } from "./ResourcesPanel"
import { useCopStore } from "../../store/useCopStore"
import type { CopOwnUnit } from "../../types/cop"

function buildResource(overrides: Partial<CopOwnUnit> = {}): CopOwnUnit {
  return {
    id: "res-1",
    unit_type: "patrulla",
    name: "Patrulla Alfa",
    status: "disponible",
    equipment: [],
    ...overrides,
  }
}

describe("ResourcesPanel", () => {
  beforeEach(() => {
    useCopStore.setState({ resources: [] })
  })

  it("muestra el mensaje de estado vacío cuando no hay recursos", () => {
    render(<ResourcesPanel />)
    expect(screen.getByText("Sin recursos registrados")).toBeInTheDocument()
  })

  it("renderiza cada recurso con su nombre, indicativo, estado y región", () => {
    useCopStore.setState({
      resources: [
        buildResource({
          id: "res-1",
          name: "Patrulla Alfa",
          call_sign: "ALFA-1",
          status: "en_ruta",
          region: "Lima",
          eta_minutes: 15,
        }),
      ],
    })

    render(<ResourcesPanel />)

    expect(screen.getByText("Patrulla Alfa")).toBeInTheDocument()
    expect(screen.getByText("ALFA-1")).toBeInTheDocument()
    expect(screen.getByText("en ruta")).toBeInTheDocument()
    expect(screen.getByText("Lima")).toBeInTheDocument()
    expect(screen.getByText("ETA: 15min")).toBeInTheDocument()
  })

  it("no muestra indicativo, región ni ETA cuando no están presentes", () => {
    useCopStore.setState({
      resources: [buildResource({ id: "res-2", name: "Brigada Bravo", unit_type: "brigada", status: "disponible" })],
    })

    render(<ResourcesPanel />)

    expect(screen.getByText("Brigada Bravo")).toBeInTheDocument()
    expect(screen.queryByText(/ETA:/)).not.toBeInTheDocument()
  })

  it("renderiza varios recursos a la vez, cada uno con su propio estado", () => {
    useCopStore.setState({
      resources: [
        buildResource({ id: "res-1", name: "Patrulla Alfa", status: "disponible" }),
        buildResource({ id: "res-2", name: "Dron Charlie", unit_type: "dron", status: "fuera_servicio" }),
      ],
    })

    render(<ResourcesPanel />)

    expect(screen.getByText("Patrulla Alfa")).toBeInTheDocument()
    expect(screen.getByText("Dron Charlie")).toBeInTheDocument()
    expect(screen.getByText("fuera servicio")).toBeInTheDocument()
  })
})
