import { useEffect, useState } from "react"
import { TileLayer } from "react-leaflet"
import {
  getBasemap,
  labelsEnabled,
  onBasemapChange,
} from "../../config/basemaps"
import { BASE_TILE_PERF, LABEL_TILE_PERF } from "./mapPerf"

export function useBasemap() {
  const [basemap, setBasemapState] = useState(getBasemap())
  const [labels, setLabels] = useState(labelsEnabled())

  useEffect(
    () =>
      onBasemapChange(() => {
        setBasemapState(getBasemap())
        setLabels(labelsEnabled())
      }),
    [],
  )

  return { basemap, labels }
}

/**
 * Capa base + rótulos (nombres de calles, avenidas, Districts) superpuestos.
 * Los basemaps de callejero y topográfico ya traen los nombres impresos en el
 * propio tile, así que solo el satélite y el oscuro necesitan la capa aparte.
 */
export function BaseTiles() {
  const { basemap, labels } = useBasemap()

  return (
    <>
      <TileLayer
        url={basemap.url}
        attribution={basemap.attribution}
        maxZoom={basemap.maxZoom}
        {...BASE_TILE_PERF}
      />
      {labels && basemap.labelsUrl && (
        <TileLayer
          url={basemap.labelsUrl}
          maxZoom={basemap.labelsMaxZoom ?? basemap.maxZoom}
          {...LABEL_TILE_PERF}
        />
      )}
    </>
  )
}
