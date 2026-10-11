import { useEffect, useState } from "react"
import { Layers, Tag } from "lucide-react"
import {
  BASEMAPS,
  getBasemap,
  labelsEnabled,
  onBasemapChange,
  setBasemap,
  setLabelsEnabled,
} from "../../config/basemaps"

export function BasemapSwitcher({ compact = false }: { compact?: boolean }) {
  const [current, setCurrent] = useState(getBasemap())
  const [labels, setLabels] = useState(labelsEnabled())
  const [open, setOpen] = useState(false)

  useEffect(
    () =>
      onBasemapChange(() => {
        setCurrent(getBasemap())
        setLabels(labelsEnabled())
      }),
    [],
  )

  const hasLabels = Boolean(current.labelsUrl)

  return (
    <div className="relative">
      <div className="flex items-center gap-1">
        <button
          onClick={() => {
            const on = !labels
            setLabelsEnabled(on)
            setLabels(on)
          }}
          disabled={!hasLabels}
          title={
            hasLabels
              ? labels
                ? "Ocultar nombres de calles"
                : "Mostrar nombres de calles"
              : "Este mapa ya muestra los nombres de calle"
          }
          aria-label="Alternar rótulos de calles"
          className={`p-1.5 rounded-lg border border-border transition-colors ${
            !hasLabels
              ? "text-text-secondary/40 cursor-not-allowed"
              : labels
                ? "text-blue-400 bg-blue-500/10"
                : "text-text-secondary hover:text-text-primary"
          }`}
        >
          <Tag className="w-3.5 h-3.5" />
        </button>

        <button
          onClick={() => setOpen(!open)}
          aria-label="Cambiar mapa base"
          className="flex items-center gap-1.5 px-2.5 py-1.5 bg-card-primary border border-border rounded-lg text-text-secondary hover:text-text-primary transition-colors"
        >
          <Layers className="w-3.5 h-3.5" />
          {!compact && <span className="text-xs">{current.label}</span>}
        </button>
      </div>

      {open && (
        <>
          <div className="fixed inset-0 z-[1000]" onClick={() => setOpen(false)} />
          <div className="absolute right-0 mt-1 z-[1001] bg-card-primary border border-border rounded-lg shadow-xl overflow-hidden min-w-[170px]">
            {Object.values(BASEMAPS).map((b) => (
              <button
                key={b.id}
                onClick={() => {
                  setBasemap(b.id)
                  setCurrent(BASEMAPS[b.id])
                  setOpen(false)
                }}
                className={`w-full text-left px-3 py-2 text-xs transition-colors hover:bg-bg-primary ${
                  current.id === b.id ? "text-blue-400 bg-bg-primary" : "text-text-secondary"
                }`}
              >
                {b.label}
                {b.labelsUrl && labels && (
                  <span className="ml-1 text-[10px] text-text-secondary">+ rótulos</span>
                )}
              </button>
            ))}
          </div>
        </>
      )}
    </div>
  )
}
