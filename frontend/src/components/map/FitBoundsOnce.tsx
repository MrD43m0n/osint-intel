import { useEffect, useRef } from "react"
import { useMap } from "react-leaflet"
import L from "leaflet"

interface FitBoundsOnceProps {
  points: Array<[number, number]>
  padding?: [number, number]
  maxZoom?: number
  /**
   * Cambiar esta clave vuelve a encuadrar. Úsalo solo cuando el usuario
   * cambia de vista explícitamente (ej. de "sismos" a "tsunamis").
   * Sin ella el mapa se encuadra una única vez al cargar.
   */
  resetKey?: string | number
}

/**
 * Encuadra los puntos UNA sola vez. Las páginas refrescan sus datos por
 * polling, y antes cada refresh llamaba a fitBounds(), lo que reseteaba el
 * zoom que el usuario habria elegido. Ahora la camara es del usuario.
 */
export function FitBoundsOnce({
  points,
  padding = [40, 40],
  maxZoom = 12,
  resetKey,
}: FitBoundsOnceProps) {
  const map = useMap()
  const fittedKey = useRef<string | number | null>(null)

  useEffect(() => {
    if (points.length === 0) return
    const key = resetKey ?? "__once__"
    if (fittedKey.current === key) return
    fittedKey.current = key
    map.fitBounds(L.latLngBounds(points), {
      padding,
      maxZoom,
      animate: false,
    })
    // padding/maxZoom son literales en los callers; no hacen falta en deps porque
    // el early-return impide re-encuadrar.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [points, map, resetKey])

  return null
}
