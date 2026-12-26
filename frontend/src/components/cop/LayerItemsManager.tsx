import { useState, useEffect } from "react"
import { Plus, Pencil, Trash2, X, MapPin, ListTree } from "lucide-react"
import { c2Service } from "../../services/c2.service"
import type { CopLayerItem, CopOperationalLayer } from "../../types/cop"
import { cn } from "../../utils/cn"

interface Props {
  open: boolean
  layer: CopOperationalLayer | null
  onClose: () => void
}

export function LayerItemsManager({ open, layer, onClose }: Props) {
  const [items, setItems] = useState<CopLayerItem[]>([])
  const [loading, setLoading] = useState(false)
  const [editingId, setEditingId] = useState<string | null>(null)
  const [parentId, setParentId] = useState<string | null>(null)
  const [name, setName] = useState("")
  const [description, setDescription] = useState("")
  const [category, setCategory] = useState("")
  const [subcategory, setSubcategory] = useState("")
  const [lat, setLat] = useState("")
  const [lng, setLng] = useState("")
  const [icon, setIcon] = useState("")
  const [saving, setSaving] = useState(false)

  useEffect(() => {
    if (open && layer) {
      loadItems()
      resetForm()
    }
    // Se recarga al abrir o cambiar de capa; loadItems depende solo de layer.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open, layer])

  async function loadItems() {
    if (!layer) return
    setLoading(true)
    try {
      const data = await c2Service.listLayerItems(layer.id)
      setItems(data)
    } catch { /* ignore */ }
    setLoading(false)
  }

  function resetForm() {
    setEditingId(null)
    setParentId(null)
    setName("")
    setDescription("")
    setCategory("")
    setSubcategory("")
    setLat("")
    setLng("")
    setIcon("")
  }

  function startEdit(item: CopLayerItem) {
    setEditingId(item.id)
    setParentId(item.parent_id || null)
    setName(item.name)
    setDescription(item.description || "")
    setCategory(item.category || "")
    setSubcategory(item.subcategory || "")
    setLat(item.lat != null ? String(item.lat) : "")
    setLng(item.lng != null ? String(item.lng) : "")
    setIcon(item.icon || "")
  }

  async function handleSave() {
    if (!layer || !name.trim()) return
    setSaving(true)
    try {
      const payload: Parameters<typeof c2Service.createLayerItem>[1] = {
        name: name.trim(),
        description: description || undefined,
        category: category || undefined,
        subcategory: subcategory || undefined,
        icon: icon || undefined,
        parent_id: parentId || undefined,
      }
      if (lat && lng) {
        payload.lat = Number(lat)
        payload.lng = Number(lng)
      }
      if (editingId) {
        await c2Service.updateLayerItem(layer.id, editingId, payload)
      } else {
        await c2Service.createLayerItem(layer.id, payload)
      }
      resetForm()
      loadItems()
    } finally {
      setSaving(false)
    }
  }

  async function handleDelete(itemId: string) {
    if (!layer) return
    await c2Service.deleteLayerItem(layer.id, itemId)
    if (editingId === itemId) resetForm()
    loadItems()
  }

  const rootItems = items.filter((i) => !i.parent_id)
  const childItems = (parentId: string) => items.filter((i) => i.parent_id === parentId)
  const renderType = layer?.render_type || "marker"

  if (!open || !layer) return null

  return (
    <div className="fixed inset-0 z-[10000] flex items-center justify-center bg-black/50">
      <div className="bg-bg-primary border border-border rounded-2xl w-full max-w-2xl mx-4 max-h-[85vh] flex flex-col shadow-2xl">
        <div className="flex items-center justify-between p-4 border-b border-border">
          <h2 className="text-sm font-bold text-text-primary uppercase tracking-wider">
            Items: {layer.name}
          </h2>
          <button onClick={onClose} className="text-text-secondary hover:text-text-primary" aria-label="Cerrar administración de items">
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="flex-1 overflow-y-auto p-4 space-y-3">
          <div className="flex items-center gap-2 mb-2">
            <span className="text-[10px] px-2 py-1 rounded-full bg-blue-600/10 text-blue-400 font-mono">{layer.id}</span>
            <span className="text-[10px] px-2 py-1 rounded-full bg-purple-600/10 text-purple-400">{renderType}</span>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div className="space-y-1.5">
              <label className="text-[10px] font-semibold text-text-secondary uppercase tracking-wider">Nombre</label>
              <input
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="Nombre del item"
                className="w-full bg-card-primary border border-border rounded-lg px-3 py-1.5 text-xs text-text-primary placeholder:text-text-secondary/50"
                aria-label="Nombre del item"
              />
            </div>
            <div className="space-y-1.5">
              <label className="text-[10px] font-semibold text-text-secondary uppercase tracking-wider">Ícono (emoji)</label>
              <input
                value={icon}
                onChange={(e) => setIcon(e.target.value)}
                placeholder="📍"
                className="w-full bg-card-primary border border-border rounded-lg px-3 py-1.5 text-xs text-text-primary placeholder:text-text-secondary/50"
                aria-label="Ícono emoji del item"
              />
            </div>
          </div>

          <div className="space-y-1.5">
            <label className="text-[10px] font-semibold text-text-secondary uppercase tracking-wider">Descripción</label>
            <textarea
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Descripción opcional"
              rows={2}
              className="w-full bg-card-primary border border-border rounded-lg px-3 py-1.5 text-xs text-text-primary placeholder:text-text-secondary/50 resize-none"
              aria-label="Descripción del item"
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div className="space-y-1.5">
              <label className="text-[10px] font-semibold text-text-secondary uppercase tracking-wider">Categoría</label>
              <input
                value={category}
                onChange={(e) => setCategory(e.target.value)}
                placeholder="Ej: riesgo, clima, seguridad"
                className="w-full bg-card-primary border border-border rounded-lg px-3 py-1.5 text-xs text-text-primary placeholder:text-text-secondary/50"
                aria-label="Categoría"
              />
            </div>
            <div className="space-y-1.5">
              <label className="text-[10px] font-semibold text-text-secondary uppercase tracking-wider">Subcategoría</label>
              <input
                value={subcategory}
                onChange={(e) => setSubcategory(e.target.value)}
                placeholder="Ej: inundación, incendio"
                className="w-full bg-card-primary border border-border rounded-lg px-3 py-1.5 text-xs text-text-primary placeholder:text-text-secondary/50"
                aria-label="Subcategoría"
              />
            </div>
          </div>

          <div className="grid grid-cols-3 gap-3">
            <div className="space-y-1.5">
              <label className="text-[10px] font-semibold text-text-secondary uppercase tracking-wider">Latitud</label>
              <input
                type="number"
                step="any"
                value={lat}
                onChange={(e) => setLat(e.target.value)}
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
                value={lng}
                onChange={(e) => setLng(e.target.value)}
                placeholder="-77.0428"
                className="w-full bg-card-primary border border-border rounded-lg px-3 py-1.5 text-xs text-text-primary placeholder:text-text-secondary/50 font-mono"
                aria-label="Longitud"
              />
            </div>
            <div className="space-y-1.5">
              <label className="text-[10px] font-semibold text-text-secondary uppercase tracking-wider">Item padre</label>
              <select
                value={parentId || ""}
                onChange={(e) => setParentId(e.target.value || null)}
                className="w-full bg-card-primary border border-border rounded-lg px-3 py-1.5 text-xs text-text-primary"
                aria-label="Item padre"
              >
                <option value="">— Ninguno —</option>
                {rootItems.map((item) => (
                  <option key={item.id} value={item.id} disabled={item.id === editingId}>{item.name}</option>
                ))}
              </select>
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
              disabled={saving || !name.trim()}
              className="flex items-center gap-1.5 px-4 py-1.5 text-xs font-medium text-white bg-blue-600 rounded-lg hover:bg-blue-700 disabled:opacity-50 transition-colors"
            >
              <Plus className="w-3.5 h-3.5" />
              {saving ? "Guardando..." : editingId ? "Actualizar item" : "Crear item"}
            </button>
          </div>

          <div className="border-t border-border pt-3">
            <p className="text-[10px] font-semibold text-text-secondary uppercase tracking-wider mb-2">
              Items ({items.length})
            </p>
            {loading ? (
              <p className="text-xs text-text-secondary">Cargando...</p>
            ) : items.length === 0 ? (
              <p className="text-xs text-text-secondary">Sin items. Agrega el primero.</p>
            ) : (
              <div className="space-y-1 max-h-60 overflow-y-auto">
                {rootItems.map((item) => (
                  <div key={item.id}>
                    <div className={cn("flex items-center justify-between px-3 py-2 rounded-lg text-xs transition-colors", editingId === item.id ? "bg-blue-600/10 ring-1 ring-blue-600/30" : "hover:bg-card-primary")}>
                      <div className="flex items-center gap-2 min-w-0">
                        <MapPin className="w-3 h-3 shrink-0 text-text-secondary" />
                        {item.icon && <span className="text-sm">{item.icon}</span>}
                        <span className="text-text-primary truncate">{item.name}</span>
                        {item.category && <span className="text-text-secondary/50 text-[10px] hidden sm:inline">{item.category}{item.subcategory ? ` / ${item.subcategory}` : ""}</span>}
                      </div>
                      <div className="flex items-center gap-1 shrink-0">
                        <button onClick={() => startEdit(item)} className="p-1 text-text-secondary hover:text-blue-400 transition-colors" aria-label="Editar item">
                          <Pencil className="w-3.5 h-3.5" />
                        </button>
                        <button onClick={() => handleDelete(item.id)} className="p-1 text-text-secondary hover:text-red-400 transition-colors" aria-label="Eliminar item">
                          <Trash2 className="w-3.5 h-3.5" />
                        </button>
                      </div>
                    </div>
                    {childItems(item.id).map((child) => (
                      <div key={child.id} className={cn("flex items-center justify-between px-3 py-2 rounded-lg text-xs transition-colors ml-6 border-l-2 border-border", editingId === child.id ? "bg-blue-600/10 ring-1 ring-blue-600/30" : "hover:bg-card-primary")}>
                        <div className="flex items-center gap-2 min-w-0">
                          <ListTree className="w-3 h-3 shrink-0 text-text-secondary" />
                          {child.icon && <span className="text-sm">{child.icon}</span>}
                          <span className="text-text-primary truncate">{child.name}</span>
                          {child.subcategory && <span className="text-text-secondary/50 text-[10px]">{child.subcategory}</span>}
                        </div>
                        <div className="flex items-center gap-1 shrink-0">
                        <button onClick={() => startEdit(child)} className="p-1 text-text-secondary hover:text-blue-400 transition-colors" aria-label="Editar sub-item">
                          <Pencil className="w-3.5 h-3.5" />
                        </button>
                        <button onClick={() => handleDelete(child.id)} className="p-1 text-text-secondary hover:text-red-400 transition-colors" aria-label="Eliminar sub-item">
                          <Trash2 className="w-3.5 h-3.5" />
                        </button>
                        </div>
                      </div>
                    ))}
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}