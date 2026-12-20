import { describe, it, expect } from "vitest"
import L from "leaflet"
import { createDivIcon } from "./layerIcon"

function iconEl(style: Parameters<typeof createDivIcon>[0]): HTMLElement {
  const icon = createDivIcon(style)
  return (icon.options as L.DivIconOptions).html as HTMLElement
}

describe("createDivIcon (PR-08)", () => {
  it("no inyecta HTML desde el emoji ni desde el color", () => {
    const el = iconEl({
      color: '"><img src=x onerror="alert(1)">',
      icon: '<img src=x onerror="alert(1)">',
    } as never)
    expect(el.querySelector("img")).toBeNull()
    expect(el.textContent?.length).toBeGreaterThan(0)
  })

  it("usa el color por defecto si el valor no es un hex válido", () => {
    const el = iconEl({ color: "red; background:url(x)" } as never)
    expect(el.style.border).toContain("rgb(59, 130, 246)")
  })

  it("acepta un color hex válido", () => {
    const el = iconEl({ color: "#10b981" } as never)
    expect(el.style.border).toContain("rgb(16, 185, 129)")
  })

  it("limita el tamaño del icono a un rango razonable", () => {
    const el = iconEl({ icon_size: 100000 } as never)
    expect(el.style.width).toBe("96px")
  })

  it("muestra el emoji como texto", () => {
    const el = iconEl({ icon: "🚓" } as never)
    expect(el.textContent).toBe("🚓")
  })
})
