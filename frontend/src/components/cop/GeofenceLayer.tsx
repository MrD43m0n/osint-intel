import { useState } from "react"
import { Circle, Popup } from "react-leaflet"
import { Pencil, Trash2, X, Check } from "lucide-react"
import { useCopStore } from "../../store/useCopStore"

function GeofencePopup({ gf }: { gf: import("../../types/cop").CopGeofence }) {
  const { updateGeofence, deleteGeofence } = useCopStore()
  const [editing, setEditing] = useState(false)
  const [name, setName] = useState(gf.name)
  const [description, setDescription] = useState(gf.description || "")

  async function handleSave() {
    await updateGeofence(gf.id, { name, description: description || undefined })
    setEditing(false)
  }

  return (
    <div className="text-text-primary min-w-[200px]">
      {editing ? (
        <div className="space-y-2">
          <input
            value={name}
            onChange={(e) => setName(e.target.value)}
            className="w-full bg-card-primary border border-border rounded px-2 py-1 text-xs text-text-primary"
            aria-label="Nombre de la geocerca"
          />
          <textarea
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            rows={2}
            className="w-full bg-card-primary border border-border rounded px-2 py-1 text-xs text-text-primary resize-none"
            aria-label="Descripción de la geocerca"
          />
          <div className="flex gap-1">
            <button onClick={handleSave} className="flex-1 flex items-center justify-center gap-1 py-1 text-[10px] bg-green-600/20 text-green-400 rounded-lg hover:bg-green-600/30">
              <Check className="w-3 h-3" /> Guardar
            </button>
            <button onClick={() => setEditing(false)} className="flex items-center justify-center gap-1 px-2 py-1 text-[10px] bg-text-secondary/20 text-text-secondary rounded-lg hover:bg-text-secondary/30" aria-label="Cancelar edición de geocerca">
              <X className="w-3 h-3" />
            </button>
          </div>
        </div>
      ) : (
        <>
          <div className="flex items-center justify-between gap-2">
            <p className="text-xs font-semibold">{gf.name}</p>
            <span className="text-[9px] px-1.5 py-0.5 rounded-full bg-blue-600/10 text-blue-400 shrink-0">{gf.geofence_type}</span>
          </div>
          {gf.description && <p className="text-[10px] text-text-secondary mt-1">{gf.description}</p>}
          <div className="flex gap-1 mt-2">
            <button
              onClick={() => setEditing(true)}
              className="flex-1 flex items-center justify-center gap-1 py-1 text-[10px] bg-blue-600/20 text-blue-400 rounded-lg hover:bg-blue-600/30 transition-colors"
            >
              <Pencil className="w-3 h-3" /> Editar
            </button>
            <button
              onClick={() => { if (confirm("¿Eliminar esta geocerca?")) deleteGeofence(gf.id) }}
              className="flex items-center justify-center gap-1 px-2 py-1 text-[10px] bg-red-600/20 text-red-400 rounded-lg hover:bg-red-600/30 transition-colors"
              aria-label="Eliminar geocerca"
            >
              <Trash2 className="w-3 h-3" />
            </button>
          </div>
        </>
      )}
    </div>
  )
}

export function GeofenceLayer() {
  const geofences = useCopStore((s) => s.geofences)

  if (geofences.length === 0) return null

  return (
    <>
      {geofences.map((gf) => {
        if (!gf.is_active) return null
        try {
          const parsed = JSON.parse(gf.geometry)
          const center = parsed.center || parsed.coordinates?.[0]?.[0]
          const radius = parsed.radius || 1000
          if (!center) return null
          return (
            <Circle
              key={gf.id}
              center={[center[1], center[0]]}
              radius={radius}
              pathOptions={{
                color: gf.color || "#3B82F6",
                fillColor: gf.color || "#3B82F6",
                fillOpacity: 0.1,
                weight: 2,
                dashArray: "5, 5",
              }}
            >
              <Popup>
                <GeofencePopup gf={gf} />
              </Popup>
            </Circle>
          )
        } catch {
          return null
        }
      })}
    </>
  )
}
