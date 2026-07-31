import { useState } from "react"
import { useSitrepStore } from "../../store/useSitrepStore"

interface Props {
  onGenerated?: () => void
}

export function SitrepGenerator({ onGenerated }: Props) {
  const generateSitrep = useSitrepStore((s) => s.generateSitrep)
  const [scope, setScope] = useState("general")
  const [region, setRegion] = useState("")
  const [threatType, setThreatType] = useState("")
  const [generating, setGenerating] = useState(false)

  const generate = async () => {
    setGenerating(true)
    try {
      const ok = await generateSitrep(scope, scope === "region" ? region : undefined, scope === "threat" ? threatType : undefined)
      if (ok && onGenerated) onGenerated()
    } finally {
      setGenerating(false)
    }
  }

  const scopeLabels: Record<string, string> = {
    general: "Reporte General",
    criticos: "Incidentes Críticos",
    region: "Por Región",
    threat: "Por Tipo de Amenaza",
    "24h": "Últimas 24 Horas",
  }

  return (
    <div className="space-y-3">
      <h3 className="text-xs font-semibold text-text-secondary uppercase tracking-wider">
        Generar SITREP
      </h3>

      <div className="space-y-2">
        <select
          value={scope}
          onChange={(e) => setScope(e.target.value)}
          className="w-full bg-bg-primary text-text-primary border border-border rounded-lg px-3 py-1.5 text-[10px]"
          aria-label="Alcance del SITREP"
        >
          {Object.entries(scopeLabels).map(([k, v]) => (
            <option key={k} value={k}>{v}</option>
          ))}
        </select>

        {scope === "region" && (
          <input
            type="text"
            value={region}
            onChange={(e) => setRegion(e.target.value)}
            placeholder="Región (ej: Lima)"
            className="w-full bg-bg-primary text-text-primary border border-border rounded-lg px-3 py-1.5 text-[10px]"
            aria-label="Región para SITREP"
          />
        )}

        {scope === "threat" && (
          <input
            type="text"
            value={threatType}
            onChange={(e) => setThreatType(e.target.value)}
            placeholder="Tipo (ej: bloqueo_vial)"
            className="w-full bg-bg-primary text-text-primary border border-border rounded-lg px-3 py-1.5 text-[10px]"
            aria-label="Tipo de amenaza para SITREP"
          />
        )}

        <button
          onClick={generate}
          disabled={generating}
          className="w-full py-1.5 bg-blue-600 text-white rounded-lg text-[10px] hover:bg-blue-700 disabled:opacity-50 transition-colors"
        >
          {generating ? "Generando..." : "Generar SITREP"}
        </button>
      </div>
    </div>
  )
}
