import { describe, it, expect } from "vitest"
import { render, screen } from "@testing-library/react"
import { SeverityBadge } from "./SeverityBadge"
import { SEVERITY_COLORS } from "../../types/cop"

describe("SeverityBadge", () => {
  it("muestra la etiqueta en español correspondiente a cada severidad", () => {
    render(<SeverityBadge severity="critico" />)
    expect(screen.getByText("Crítico")).toBeInTheDocument()
  })

  it("renderiza las distintas severidades con su propia etiqueta", () => {
    const cases: Array<[import("../../types/cop").Severity, string]> = [
      ["alto", "Alto"],
      ["medio", "Medio"],
      ["bajo", "Bajo"],
      ["informativo", "Info"],
    ]
    for (const [severity, label] of cases) {
      const { unmount } = render(<SeverityBadge severity={severity} />)
      expect(screen.getByText(label)).toBeInTheDocument()
      unmount()
    }
  })

  it("aplica el color correspondiente a la severidad", () => {
    render(<SeverityBadge severity="alto" />)
    const badge = screen.getByText("Alto").closest("span")
    expect(badge).toHaveStyle({ color: SEVERITY_COLORS.alto })
  })

  it("acepta className adicional", () => {
    render(<SeverityBadge severity="bajo" className="custom-class" />)
    const badge = screen.getByText("Bajo").closest("span")
    expect(badge?.className).toContain("custom-class")
  })
})
