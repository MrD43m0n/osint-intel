import { describe, it, expect } from "vitest"
import { splitShapesAndPoints, toLayerFeature } from "./layerFeatures"

describe("toLayerFeature (PR-15)", () => {
  it("normaliza latitud/longitud de SUTRAN", () => {
    const f = toLayerFeature({ id: "1", latitud: -12.05, longitud: -77.04, title: "Bloqueo" })
    expect(f).toMatchObject({ id: "1", lat: -12.05, lng: -77.04, name: "Bloqueo" })
  })

  it("no lanza con geometry inválida", () => {
    expect(() => toLayerFeature({ id: "2", geometry: "{no es json" })).not.toThrow()
    expect(toLayerFeature({ id: "2", geometry: "{no es json" }).coordinates).toBeUndefined()
  })

  it("lee coordinates y radius de geometry en texto", () => {
    const f = toLayerFeature({ geometry: JSON.stringify({ radius: 500, coordinates: [[1, 2], [3, 4]] }) })
    expect(f.radius).toBe(500)
    expect(f.coordinates).toEqual([[1, 2], [3, 4]])
  })
})

describe("splitShapesAndPoints (PR-15)", () => {
  it("separa líneas válidas de puntos y descarta lo que no es ninguna", () => {
    const line = { id: "l", coordinates: [[1, 2], [3, 4]] as [number, number][] }
    const point = { id: "p", lat: -12, lng: -77 }
    const empty = { id: "e" }
    const { shapes, points } = splitShapesAndPoints([line, point, empty], 2)
    expect(shapes).toEqual([line])
    expect(points).toEqual([point])
  })
})
