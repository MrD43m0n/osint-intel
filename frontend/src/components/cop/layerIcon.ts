import L from "leaflet"
import type { LayerStyleConfig } from "../../types/cop"

// style_config lo escribe un usuario de la capa y el backend lo acepta sin validar (PR-08).
// Por eso el icono se construye como DOM: el color se valida como hex y el icono se escribe
// con textContent, nunca interpolado en HTML.
const HEX_COLOR = /^#[0-9a-fA-F]{3}([0-9a-fA-F]{3})?$/

export function createDivIcon(style: LayerStyleConfig): L.DivIcon {
  const color = typeof style.color === "string" && HEX_COLOR.test(style.color) ? style.color : "#3B82F6"
  const rawIcon = typeof style.icon === "string" ? style.icon : ""
  const emoji = rawIcon.slice(0, 4) || "📍"
  const rawSize = Number(style.icon_size)
  const size = Number.isFinite(rawSize) && rawSize > 0 ? Math.min(Math.max(rawSize, 8), 96) : 28

  const el = document.createElement("div")
  Object.assign(el.style, {
    width: `${size}px`,
    height: `${size}px`,
    background: `${color}20`,
    border: `2px solid ${color}`,
    borderRadius: "4px",
    display: "flex",
    alignItems: "center",
    justifyContent: "center",
    fontSize: `${Math.round(size * 0.5)}px`,
  })
  el.textContent = emoji

  return L.divIcon({
    html: el,
    className: "",
    iconSize: [size, size],
    iconAnchor: [size / 2, size / 2],
  })
}
