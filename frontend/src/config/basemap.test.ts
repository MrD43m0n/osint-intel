import { describe, it, expect } from "vitest"
import { resolveBasemap, FALLBACK_BASEMAP } from "./basemap"

describe("resolveBasemap", () => {
  it("usa Esri Dark Gray sin clave por defecto", () => {
    const cfg = resolveBasemap({})
    expect(cfg.url).toContain("World_Dark_Gray_Base")
    expect(cfg.url).not.toContain("cartocdn")
    expect(cfg.maxNativeZoom).toBe(16)
  })

  it("permite sobreescribir URL, atribución y zoom por entorno", () => {
    const cfg = resolveBasemap({
      VITE_MAP_TILE_URL: "https://tiles.example.com/{z}/{x}/{y}.png",
      VITE_MAP_TILE_ATTRIBUTION: "Ejemplo",
      VITE_MAP_TILE_MAX_ZOOM: "19",
    })
    expect(cfg.url).toBe("https://tiles.example.com/{z}/{x}/{y}.png")
    expect(cfg.attribution).toBe("Ejemplo")
    expect(cfg.maxNativeZoom).toBe(19)
    expect(cfg.maxZoom).toBe(19)
  })

  it("sustituye {apiKey} cuando hay clave", () => {
    const cfg = resolveBasemap({
      VITE_MAP_TILE_URL: "https://tiles.example.com/{z}/{x}/{y}.png?key={apiKey}",
      VITE_MAP_API_KEY: "abc 123",
    })
    expect(cfg.url).toBe("https://tiles.example.com/{z}/{x}/{y}.png?key=abc%20123")
  })

  it("cae al default si la URL exige {apiKey} y no hay clave", () => {
    const cfg = resolveBasemap({ VITE_MAP_TILE_URL: "https://tiles.example.com/{z}/{x}/{y}.png?key={apiKey}" })
    expect(cfg.url).toContain("World_Dark_Gray_Base")
  })

  it("ignora un zoom máximo inválido", () => {
    const cfg = resolveBasemap({ VITE_MAP_TILE_URL: "https://tiles.example.com/{z}/{x}/{y}.png", VITE_MAP_TILE_MAX_ZOOM: "abc" })
    expect(cfg.maxNativeZoom).toBe(16)
  })

  it("el fallback es OpenStreetMap", () => {
    expect(FALLBACK_BASEMAP.url).toContain("tile.openstreetmap.org")
  })
})
