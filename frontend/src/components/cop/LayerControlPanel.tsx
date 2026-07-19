import { useState } from "react"
import { Shield, AlertTriangle, Flame, Route, Activity, Newspaper, CloudRain, Building2, Truck, MessageCircle, Map, Settings } from "lucide-react"
import type { LayerCategory } from "../../types/cop"
import { useCopStore } from "../../store/useCopStore"
import { cn } from "../../utils/cn"
import { LayerAdminPanel } from "./LayerAdminPanel"

const CATEGORY_LABELS: Record<LayerCategory, string> = {
  security: "Seguridad",
  transporte: "Transporte",
  desastres: "Desastres",
  emergencia: "Emergencia",
  inteligencia: "Inteligencia",
  ambiente: "Ambiente",
  infraestructura: "Infraestructura",
  tactico: "Táctico",
}

const CATEGORY_COLORS: Record<LayerCategory, string> = {
  security: "#EF4444",
  transporte: "#F97316",
  desastres: "#EAB308",
  emergencia: "#EF4444",
  inteligencia: "#8B5CF6",
  ambiente: "#06B6D4",
  infraestructura: "#3B82F6",
  tactico: "#10B981",
}

function LayerIcon({ icon }: { icon?: string }) {
  const icons: Record<string, React.ReactNode> = {
    Shield: <Shield className="w-4 h-4" />,
    Route: <Route className="w-4 h-4" />,
    Activity: <Activity className="w-4 h-4" />,
    Flame: <Flame className="w-4 h-4" />,
    Newspaper: <Newspaper className="w-4 h-4" />,
    CloudRain: <CloudRain className="w-4 h-4" />,
    Building2: <Building2 className="w-4 h-4" />,
    Truck: <Truck className="w-4 h-4" />,
    MessageCircle: <MessageCircle className="w-4 h-4" />,
    TriangleAlert: <AlertTriangle className="w-4 h-4" />,
    Map: <Map className="w-4 h-4" />,
  }
  return icon && icon in icons ? <>{icons[icon]}</> : <Shield className="w-4 h-4" />
}

export function LayerControlPanel() {
  const { layers, activeLayers, setLayer } = useCopStore()
  const [adminOpen, setAdminOpen] = useState(false)
  const categories = [...new Set(layers.map((l) => l.category))] as LayerCategory[]

  return (
    <div className="bg-bg-secondary border border-border rounded-xl p-3 space-y-3">
      <div className="flex items-center justify-between">
        <h3 className="text-xs font-semibold text-text-primary uppercase tracking-wider">Capas Operacionales</h3>
        <button
          onClick={() => setAdminOpen(true)}
          className="p-1 text-text-secondary hover:text-blue-400 transition-colors"
          title="Administrar capas"
          aria-label="Administrar capas"
        >
          <Settings className="w-3.5 h-3.5" />
        </button>
      </div>
      <LayerAdminPanel open={adminOpen} onClose={() => setAdminOpen(false)} />
      {categories.map((cat) => (
        <div key={cat}>
          <div className="flex items-center gap-2 mb-1.5">
            <div className="w-2 h-2 rounded-full" style={{ backgroundColor: CATEGORY_COLORS[cat] || "#6B7280" }} />
            <span className="text-[10px] font-medium text-text-secondary uppercase tracking-wider">{CATEGORY_LABELS[cat] || cat}</span>
          </div>
          <div className="space-y-0.5 ml-4">
            {layers
              .filter((l) => l.category === cat)
              .map((layer) => (
                <button
                  key={layer.id}
                  onClick={() => setLayer(layer.id, !activeLayers.has(layer.id))}
                  className={cn(
                    "w-full flex items-center gap-2 px-2 py-1.5 rounded-lg text-xs transition-all duration-200",
                    activeLayers.has(layer.id)
                      ? "bg-blue-600/10 text-blue-400"
                      : "text-text-secondary hover:bg-card-primary hover:text-text-primary"
                  )}
                  aria-label={layer.name}
                >
                  <div
                    className={cn(
                      "w-3.5 h-3.5 rounded border flex items-center justify-center transition-colors",
                      activeLayers.has(layer.id) ? "bg-blue-600 border-blue-600" : "border-border"
                    )}
                  >
                    {activeLayers.has(layer.id) && (
                      <svg className="w-2.5 h-2.5 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={3} d="M5 13l4 4L19 7" />
                      </svg>
                    )}
                  </div>
                  <LayerIcon icon={layer.icon} />
                  <span>{layer.name}</span>
                </button>
              ))}
          </div>
        </div>
      ))}
    </div>
  )
}
