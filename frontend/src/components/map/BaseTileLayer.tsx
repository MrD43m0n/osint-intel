import { useMemo, useRef, useState } from "react"
import { TileLayer } from "react-leaflet"
import { BASEMAP, FALLBACK_BASEMAP } from "../../config/basemap"

// Cuántos errores de carga de tiles seguidos (sin ningún tile cargado entre medias)
// disparan el cambio al basemap de respaldo.
const ERROR_THRESHOLD = 6

// Basemap único para todos los mapas. Usa solo `TileLayer` de react-leaflet (sin hooks de
// mapa) para seguir siendo compatible con los mocks de react-leaflet de los tests.
export function BaseTileLayer() {
  const [useFallback, setUseFallback] = useState(false)
  const errorCount = useRef(0)
  const config = useFallback ? FALLBACK_BASEMAP : BASEMAP

  const eventHandlers = useMemo(
    () => ({
      tileerror: () => {
        errorCount.current += 1
        if (errorCount.current >= ERROR_THRESHOLD) setUseFallback(true)
      },
      tileload: () => {
        errorCount.current = 0
      },
    }),
    []
  )

  return (
    <TileLayer
      key={config.url}
      url={config.url}
      attribution={config.attribution}
      maxZoom={config.maxZoom}
      maxNativeZoom={config.maxNativeZoom}
      eventHandlers={useFallback ? undefined : eventHandlers}
    />
  )
}
