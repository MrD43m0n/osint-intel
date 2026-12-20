import { useState } from "react"
import { Plus, Pencil, Trash2, X, MapPin } from "lucide-react"
import { useCopStore } from "../../store/useCopStore"
import type { CopCriticalAsset } from "../../types/cop"
import { cn } from "../../utils/cn"

const ASSET_TYPES = [
  "hospital", "comisaria", "aeropuerto", "puente",
  "base_militar", "central_electrica", "antena", "puerto", "carretera",
]

const ASSET_TYPE_LABELS: Record<string, string> = {
  hospital: "Hospital",
  comisaria: "Comisaría",
  aeropuerto: "Aeropuerto",
  puente: "Puente",
  base_militar: "Base Militar",
  central_electrica: "Central Eléctrica",
  antena: "Antena",
  puerto: "Puerto",
  carretera: "Carretera",
}

interface AssetForm {
  asset_type: string
  name: string
  description: string
  lat: string
  lng: string
  region: string
  status: string
  capacity: string
  contact: string
}

const emptyForm: AssetForm = {
  asset_type: "hospital",
  name: "",
  description: "",
  lat: "",
  lng: "",
  region: "",
  status: "operativo",
  capacity: "",
  contact: "",
}

interface Props {
  open: boolean
  onClose: () => void
  initialEditAsset?: CopCriticalAsset | null
}

function formFromAsset(asset: CopCriticalAsset): AssetForm {
  return {
    asset_type: asset.asset_type,
    name: asset.name,
    description: asset.description || "",
    lat: String(asset.lat),
    lng: String(asset.lng),
    region: asset.region || "",
    status: asset.status,
    capacity: asset.capacity || "",
    contact: asset.contact || "",
  }
}

export function CriticalAssetManager({ open, onClose, initialEditAsset }: Props) {
  // El diálogo se monta sólo cuando está abierto: el formulario se inicializa desde el activo
  // a editar al montar, sin copiar props a estado dentro de un efecto (PR-34).
  if (!open) return null
  return <AssetManagerDialog onClose={onClose} initialEditAsset={initialEditAsset} />
}

function AssetManagerDialog({ onClose, initialEditAsset }: Omit<Props, "open">) {
  const { criticalAssets, createCriticalAsset, updateCriticalAsset, deleteCriticalAsset } = useCopStore()
  const [editingId, setEditingId] = useState<string | null>(initialEditAsset?.id ?? null)
  const [form, setForm] = useState<AssetForm>(() => (initialEditAsset ? formFromAsset(initialEditAsset) : emptyForm))
  const [saving, setSaving] = useState(false)

  function resetForm() {
    setForm(emptyForm)
    setEditingId(null)
  }

  function startEdit(asset: CopCriticalAsset) {
    setForm({
      asset_type: asset.asset_type,
      name: asset.name,
      description: asset.description || "",
      lat: String(asset.lat),
      lng: String(asset.lng),
      region: asset.region || "",
      status: asset.status,
      capacity: asset.capacity || "",
      contact: asset.contact || "",
    })
    setEditingId(asset.id)
  }

  async function handleSave() {
    if (!form.name.trim() || !form.lat || !form.lng) return
    setSaving(true)
    try {
      const payload = {
        asset_type: form.asset_type,
        name: form.name,
        description: form.description || undefined,
        lat: Number(form.lat),
        lng: Number(form.lng),
        region: form.region || undefined,
        status: form.status,
        capacity: form.capacity || undefined,
        contact: form.contact || undefined,
      }
      if (editingId) {
        await updateCriticalAsset(editingId, payload)
      } else {
        await createCriticalAsset(payload)
      }
      resetForm()
    } finally {
      setSaving(false)
    }
  }

  async function handleDelete(id: string) {
    await deleteCriticalAsset(id)
    if (editingId === id) resetForm()
  }

  return (
    <div className="fixed inset-0 z-[10000] flex items-center justify-center bg-black/50">
      <div className="bg-bg-primary border border-border rounded-2xl w-full max-w-lg mx-4 max-h-[85vh] flex flex-col shadow-2xl">
        <div className="flex items-center justify-between p-4 border-b border-border">
          <h2 className="text-sm font-bold text-text-primary uppercase tracking-wider">
            Gestión de Activos Críticos
          </h2>
          <button onClick={onClose} className="text-text-secondary hover:text-text-primary" aria-label="Cerrar">
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="flex-1 overflow-y-auto p-4 space-y-3">
          <div className="grid grid-cols-2 gap-3">
            <div className="space-y-1.5">
              <label className="text-[10px] font-semibold text-text-secondary uppercase tracking-wider">Tipo</label>
              <select
                value={form.asset_type}
                onChange={(e) => setForm((f) => ({ ...f, asset_type: e.target.value }))}
                className="w-full bg-card-primary border border-border rounded-lg px-3 py-1.5 text-xs text-text-primary"
                aria-label="Tipo de activo"
              >
                {ASSET_TYPES.map((t) => (
                  <option key={t} value={t}>{ASSET_TYPE_LABELS[t] || t}</option>
                ))}
              </select>
            </div>
            <div className="space-y-1.5">
              <label className="text-[10px] font-semibold text-text-secondary uppercase tracking-wider">Estado</label>
              <select
                value={form.status}
                onChange={(e) => setForm((f) => ({ ...f, status: e.target.value }))}
                className="w-full bg-card-primary border border-border rounded-lg px-3 py-1.5 text-xs text-text-primary"
                aria-label="Estado del activo"
              >
                <option value="operativo">Operativo</option>
                <option value="limitado">Limitado</option>
                <option value="no_operativo">No operativo</option>
                <option value="en_construccion">En construcción</option>
              </select>
            </div>
          </div>

          <div className="space-y-1.5">
            <label className="text-[10px] font-semibold text-text-secondary uppercase tracking-wider">Nombre</label>
            <input
              value={form.name}
              onChange={(e) => setForm((f) => ({ ...f, name: e.target.value }))}
              placeholder="Nombre del activo"
              className="w-full bg-card-primary border border-border rounded-lg px-3 py-1.5 text-xs text-text-primary placeholder:text-text-secondary/50"
              aria-label="Nombre del activo"
            />
          </div>

          <div className="space-y-1.5">
            <label className="text-[10px] font-semibold text-text-secondary uppercase tracking-wider">Descripción</label>
            <textarea
              value={form.description}
              onChange={(e) => setForm((f) => ({ ...f, description: e.target.value }))}
              placeholder="Descripción opcional"
              rows={2}
              className="w-full bg-card-primary border border-border rounded-lg px-3 py-1.5 text-xs text-text-primary placeholder:text-text-secondary/50 resize-none"
              aria-label="Descripción del activo"
            />
          </div>

          <div className="grid grid-cols-3 gap-3">
            <div className="space-y-1.5">
              <label className="text-[10px] font-semibold text-text-secondary uppercase tracking-wider">Latitud</label>
              <input
                type="number"
                step="any"
                value={form.lat}
                onChange={(e) => setForm((f) => ({ ...f, lat: e.target.value }))}
                placeholder="-12.0464"
                className="w-full bg-card-primary border border-border rounded-lg px-3 py-1.5 text-xs text-text-primary placeholder:text-text-secondary/50 font-mono"
                aria-label="Latitud"
              />
            </div>
            <div className="space-y-1.5">
              <label className="text-[10px] font-semibold text-text-secondary uppercase tracking-wider">Longitud</label>
              <input
                type="number"
                step="any"
                value={form.lng}
                onChange={(e) => setForm((f) => ({ ...f, lng: e.target.value }))}
                placeholder="-77.0428"
                className="w-full bg-card-primary border border-border rounded-lg px-3 py-1.5 text-xs text-text-primary placeholder:text-text-secondary/50 font-mono"
                aria-label="Longitud"
              />
            </div>
            <div className="space-y-1.5">
              <label className="text-[10px] font-semibold text-text-secondary uppercase tracking-wider">Región</label>
              <input
                value={form.region}
                onChange={(e) => setForm((f) => ({ ...f, region: e.target.value }))}
                placeholder="Lima"
                className="w-full bg-card-primary border border-border rounded-lg px-3 py-1.5 text-xs text-text-primary placeholder:text-text-secondary/50"
                aria-label="Región"
              />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div className="space-y-1.5">
              <label className="text-[10px] font-semibold text-text-secondary uppercase tracking-wider">Capacidad</label>
              <input
                value={form.capacity}
                onChange={(e) => setForm((f) => ({ ...f, capacity: e.target.value }))}
                placeholder="50 camas"
                className="w-full bg-card-primary border border-border rounded-lg px-3 py-1.5 text-xs text-text-primary placeholder:text-text-secondary/50"
                aria-label="Capacidad"
              />
            </div>
            <div className="space-y-1.5">
              <label className="text-[10px] font-semibold text-text-secondary uppercase tracking-wider">Contacto</label>
              <input
                value={form.contact}
                onChange={(e) => setForm((f) => ({ ...f, contact: e.target.value }))}
                placeholder="+51 999 888 777"
                className="w-full bg-card-primary border border-border rounded-lg px-3 py-1.5 text-xs text-text-primary placeholder:text-text-secondary/50"
                aria-label="Contacto"
              />
            </div>
          </div>

          <div className="flex gap-2">
            {editingId && (
              <button onClick={resetForm} className="px-4 py-1.5 text-xs text-text-secondary hover:text-text-primary transition-colors">
                Cancelar
              </button>
            )}
            <button
              onClick={handleSave}
              disabled={saving || !form.name.trim() || !form.lat || !form.lng}
              className="flex items-center gap-1.5 px-4 py-1.5 text-xs font-medium text-white bg-blue-600 rounded-lg hover:bg-blue-700 disabled:opacity-50 transition-colors"
            >
              <Plus className="w-3.5 h-3.5" />
              {saving ? "Guardando..." : editingId ? "Actualizar activo" : "Crear activo"}
            </button>
          </div>

          <div className="border-t border-border pt-3">
            <p className="text-[10px] font-semibold text-text-secondary uppercase tracking-wider mb-2">
              Activos existentes ({criticalAssets.length})
            </p>
            <div className="space-y-1 max-h-48 overflow-y-auto">
              {criticalAssets.map((asset) => (
                <div
                  key={asset.id}
                  className={cn(
                    "flex items-center justify-between px-3 py-2 rounded-lg text-xs transition-colors",
                    editingId === asset.id ? "bg-blue-600/10 ring-1 ring-blue-600/30" : "hover:bg-card-primary"
                  )}
                >
                  <div className="flex items-center gap-2 min-w-0">
                    <MapPin className="w-3 h-3 shrink-0 text-text-secondary" />
                    <span className="text-text-primary truncate">{asset.name}</span>
                    <span className="text-text-secondary/50 text-[10px] hidden sm:inline">{ASSET_TYPE_LABELS[asset.asset_type] || asset.asset_type}</span>
                  </div>
                  <div className="flex items-center gap-1 shrink-0">
                    <button onClick={() => startEdit(asset)} className="p-1 text-text-secondary hover:text-blue-400 transition-colors" title="Editar" aria-label="Editar activo">
                      <Pencil className="w-3.5 h-3.5" />
                    </button>
                    <button onClick={() => handleDelete(asset.id)} className="p-1 text-text-secondary hover:text-red-400 transition-colors" title="Eliminar" aria-label="Eliminar activo">
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}