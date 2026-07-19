import { useCopStore } from "../../store/useCopStore"
import { Truck, Shield, Drone, Ambulance as AmbulanceIcon, Users } from "lucide-react"

const UNIT_ICONS: Record<string, React.ReactNode> = {
  patrulla: <Shield className="w-4 h-4" />,
  brigada: <Users className="w-4 h-4" />,
  dron: <Drone className="w-4 h-4" />,
  vehiculo: <Truck className="w-4 h-4" />,
  convoy: <Truck className="w-4 h-4" />,
  equipo_medico: <AmbulanceIcon className="w-4 h-4" />,
}

const STATUS_COLORS: Record<string, string> = {
  disponible: "#10B981",
  en_ruta: "#3B82F6",
  asignado: "#F97316",
  fuera_servicio: "#EF4444",
}

export function ResourcesPanel() {
  const resources = useCopStore((s) => s.resources)

  return (
    <div className="bg-bg-secondary border border-border rounded-xl p-3">
      <h3 className="text-[10px] font-semibold text-text-primary uppercase tracking-wider mb-2">Recursos Disponibles</h3>
      <div className="space-y-1">
        {resources.map((r) => (
          <div key={r.id} className="flex items-center gap-2 p-1.5 rounded-lg hover:bg-card-primary transition-colors">
            <div className="w-6 h-6 rounded-md bg-card-primary flex items-center justify-center">
              {UNIT_ICONS[r.unit_type] || <Truck className="w-4 h-4" />}
            </div>
            <div className="flex-1 min-w-0">
              <div className="flex items-center gap-1.5">
                <span className="text-[11px] font-medium text-text-primary truncate">{r.name}</span>
                {r.call_sign && <span className="text-[9px] text-text-secondary">{r.call_sign}</span>}
              </div>
              <div className="flex items-center gap-2 text-[9px] text-text-secondary">
                <span className="flex items-center gap-1">
                  <span
                    className="w-1.5 h-1.5 rounded-full"
                    style={{ backgroundColor: STATUS_COLORS[r.status] || "#6B7280" }}
                  />
                  {r.status.replace(/_/g, " ")}
                </span>
                {r.region && <span>{r.region}</span>}
                {r.eta_minutes != null && <span>ETA: {r.eta_minutes}min</span>}
              </div>
            </div>
          </div>
        ))}
        {resources.length === 0 && (
          <p className="text-[10px] text-text-secondary text-center py-4">Sin recursos registrados</p>
        )}
      </div>
    </div>
  )
}
