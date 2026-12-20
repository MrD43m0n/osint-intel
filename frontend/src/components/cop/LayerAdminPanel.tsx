import { useState } from "react"
import { X, Plus, Pencil, Trash2, ListTree } from "lucide-react"
import type { CopOperationalLayer, LayerCategory, LayerRenderType, LayerStyleConfig } from "../../types/cop"
import { useCopStore } from "../../store/useCopStore"
import { LayerItemsManager } from "./LayerItemsManager"
import { cn } from "../../utils/cn"

const CATEGORIES: LayerCategory[] = [
  "security", "transporte", "desastres", "emergencia",
  "inteligencia", "ambiente", "infraestructura", "tactico",
]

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

const ICON_OPTIONS = [
  "Shield", "Route", "Activity", "Flame", "Newspaper",
  "CloudRain", "Building2", "Truck", "MessageCircle",
  "TriangleAlert", "Map",
]

const RENDER_TYPE_LABELS: Record<LayerRenderType, string> = {
  marker: "Marcadores (📍)",
  circle: "Círculos (áreas)",
  polyline: "Líneas (rutas)",
  polygon: "Polígonos (zonas)",
  heatmap: "Mapa de calor",
  circle_marker: "Puntos de calor (círculos pequeños)",
}

const RENDER_TYPE_OPTIONS: LayerRenderType[] = [
  "marker", "circle", "polyline", "polygon", "heatmap", "circle_marker",
]

interface LayerForm {
  id: string
  name: string
  description: string
  category: LayerCategory
  icon: string
  enabled_by_default: boolean
  order: number
  source_endpoint: string
  render_type: LayerRenderType
  style_color: string
  style_fill_color: string
  style_fill_opacity: number
  style_weight: number
  style_radius: number
  style_icon: string
}

const emptyForm: LayerForm = {
  id: "",
  name: "",
  description: "",
  category: "security",
  icon: "Shield",
  enabled_by_default: false,
  order: 0,
  source_endpoint: "",
  render_type: "marker",
  style_color: "#3B82F6",
  style_fill_color: "#3B82F6",
  style_fill_opacity: 0.15,
  style_weight: 2,
  style_radius: 1000,
  style_icon: "📍",
}

interface Props {
  open: boolean
  onClose: () => void
}

export function LayerAdminPanel({ open, onClose }: Props) {
  const { layers, addLayer, updateLayer, removeLayer } = useCopStore()
  const [editingId, setEditingId] = useState<string | null>(null)
  const [form, setForm] = useState<LayerForm>(emptyForm)
  const [saving, setSaving] = useState(false)
  const [itemsManagerLayer, setItemsManagerLayer] = useState<CopOperationalLayer | null>(null)

  if (!open) return null

  function resetForm() {
    setForm(emptyForm)
    setEditingId(null)
  }

  function startEdit(layer: CopOperationalLayer) {
    const sc = layer.style_config || {}
    setForm({
      id: layer.id,
      name: layer.name,
      description: layer.description || "",
      category: layer.category,
      icon: layer.icon || "Shield",
      enabled_by_default: layer.enabled_by_default,
      order: layer.order,
      source_endpoint: layer.source_endpoint || "",
      render_type: layer.render_type || "marker",
      style_color: sc.color || "#3B82F6",
      style_fill_color: sc.fill_color || "#3B82F6",
      style_fill_opacity: sc.fill_opacity ?? 0.15,
      style_weight: sc.weight ?? 2,
      style_radius: sc.radius ?? 1000,
      style_icon: sc.icon || "📍",
    })
    setEditingId(layer.id)
  }

  function buildPayload() {
    const { style_color, style_fill_color, style_fill_opacity, style_weight, style_radius, style_icon, ...rest } = form
    const style_config: LayerStyleConfig = {
      color: style_color,
      fill_color: style_fill_color,
      fill_opacity: style_fill_opacity,
      weight: style_weight,
      radius: style_radius,
      icon: style_icon,
    }
    return { ...rest, style_config }
  }

  async function handleSave() {
    if (!form.name.trim() || (!editingId && !form.id.trim())) return
    setSaving(true)
    try {
      if (editingId) {
        // `id` no se envía al actualizar: undefined se omite al serializar el JSON.
        const rest = { ...buildPayload(), id: undefined }
        await updateLayer(editingId, rest)
      } else {
        await addLayer(buildPayload())
      }
      resetForm()
    } finally {
      setSaving(false)
    }
  }

  async function handleDelete(id: string) {
    await removeLayer(id)
    if (editingId === id) resetForm()
  }

  return (
    <div className="fixed inset-0 z-[10000] flex items-center justify-center bg-black/50">
      <div className="bg-bg-primary border border-border rounded-2xl w-full max-w-2xl mx-4 max-h-[85vh] flex flex-col shadow-2xl">
        <div className="flex items-center justify-between p-4 border-b border-border">
          <h2 className="text-sm font-bold text-text-primary uppercase tracking-wider">
            Administrar Capas Operacionales
          </h2>
          <button onClick={onClose} className="text-text-secondary hover:text-text-primary" aria-label="Cerrar administración de capas">
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="flex-1 overflow-y-auto p-4 space-y-4">
          <div className="grid grid-cols-[1fr_auto] gap-3 items-start">
            <div className="space-y-2">
              <label className="text-[10px] font-semibold text-text-secondary uppercase tracking-wider">ID</label>
              <input
                value={form.id}
                onChange={(e) => setForm((f) => ({ ...f, id: e.target.value }))}
                disabled={!!editingId}
                placeholder="identificador_unico"
                className="w-full bg-card-primary border border-border rounded-lg px-3 py-1.5 text-xs text-text-primary placeholder:text-text-secondary/50 disabled:opacity-50"
                aria-label="ID de la capa"
              />
            </div>
            <div className="space-y-2 w-24">
              <label className="text-[10px] font-semibold text-text-secondary uppercase tracking-wider">Orden</label>
              <input
                type="number"
                value={form.order}
                onChange={(e) => setForm((f) => ({ ...f, order: Number(e.target.value) }))}
                className="w-full bg-card-primary border border-border rounded-lg px-3 py-1.5 text-xs text-text-primary"
                aria-label="Orden de la capa"
              />
            </div>
          </div>

          <div className="space-y-2">
            <label className="text-[10px] font-semibold text-text-secondary uppercase tracking-wider">Nombre</label>
            <input
              value={form.name}
              onChange={(e) => setForm((f) => ({ ...f, name: e.target.value }))}
              placeholder="Nombre de la capa"
              className="w-full bg-card-primary border border-border rounded-lg px-3 py-1.5 text-xs text-text-primary placeholder:text-text-secondary/50"
              aria-label="Nombre de la capa"
            />
          </div>

          <div className="space-y-2">
            <label className="text-[10px] font-semibold text-text-secondary uppercase tracking-wider">Descripción</label>
            <textarea
              value={form.description}
              onChange={(e) => setForm((f) => ({ ...f, description: e.target.value }))}
              placeholder="Descripción opcional"
              rows={2}
              className="w-full bg-card-primary border border-border rounded-lg px-3 py-1.5 text-xs text-text-primary placeholder:text-text-secondary/50 resize-none"
              aria-label="Descripción de la capa"
            />
          </div>

          <div className="grid grid-cols-3 gap-3">
            <div className="space-y-2">
              <label className="text-[10px] font-semibold text-text-secondary uppercase tracking-wider">Categoría</label>
              <select
                value={form.category}
                onChange={(e) => setForm((f) => ({ ...f, category: e.target.value as LayerCategory }))}
                className="w-full bg-card-primary border border-border rounded-lg px-3 py-1.5 text-xs text-text-primary"
                aria-label="Categoría"
              >
                {CATEGORIES.map((cat) => (
                  <option key={cat} value={cat}>{CATEGORY_LABELS[cat]}</option>
                ))}
              </select>
            </div>
            <div className="space-y-2">
              <label className="text-[10px] font-semibold text-text-secondary uppercase tracking-wider">Icono (panel)</label>
              <select
                value={form.icon}
                onChange={(e) => setForm((f) => ({ ...f, icon: e.target.value }))}
                className="w-full bg-card-primary border border-border rounded-lg px-3 py-1.5 text-xs text-text-primary"
                aria-label="Icono del panel"
              >
                {ICON_OPTIONS.map((ico) => (
                  <option key={ico} value={ico}>{ico}</option>
                ))}
              </select>
            </div>
            <div className="space-y-2">
              <label className="text-[10px] font-semibold text-text-secondary uppercase tracking-wider">Tipo de render</label>
              <select
                value={form.render_type}
                onChange={(e) => setForm((f) => ({ ...f, render_type: e.target.value as LayerRenderType }))}
                className="w-full bg-card-primary border border-border rounded-lg px-3 py-1.5 text-xs text-text-primary"
                aria-label="Tipo de renderizado"
              >
                {RENDER_TYPE_OPTIONS.map((rt) => (
                  <option key={rt} value={rt}>{RENDER_TYPE_LABELS[rt]}</option>
                ))}
              </select>
            </div>
          </div>

          <div className="border-t border-border pt-3">
            <p className="text-[10px] font-semibold text-text-secondary uppercase tracking-wider mb-2">Estilo visual en el mapa</p>
            <div className="grid grid-cols-3 gap-3">
              <div className="space-y-2">
                <label className="text-[10px] text-text-secondary">Color</label>
                <div className="flex gap-2">
                  <input
                    type="color"
                    value={form.style_color}
                    onChange={(e) => setForm((f) => ({ ...f, style_color: e.target.value }))}
                    className="w-8 h-8 rounded cursor-pointer bg-transparent border-0"
                    aria-label="Color principal"
                  />
                  <input
                    value={form.style_color}
                    onChange={(e) => setForm((f) => ({ ...f, style_color: e.target.value }))}
                    className="flex-1 bg-card-primary border border-border rounded-lg px-2 py-1.5 text-[10px] text-text-primary font-mono"
                    aria-label="Color (hexadecimal)"
                  />
                </div>
              </div>
              {(form.render_type === "circle" || form.render_type === "polygon" || form.render_type === "circle_marker") && (
                <div className="space-y-2">
                  <label className="text-[10px] text-text-secondary">Color de relleno</label>
                  <div className="flex gap-2">
                    <input
                      type="color"
                      value={form.style_fill_color}
                      onChange={(e) => setForm((f) => ({ ...f, style_fill_color: e.target.value }))}
                      className="w-8 h-8 rounded cursor-pointer bg-transparent border-0"
                      aria-label="Color de relleno"
                    />
                    <input
                      value={form.style_fill_color}
                      onChange={(e) => setForm((f) => ({ ...f, style_fill_color: e.target.value }))}
                      className="flex-1 bg-card-primary border border-border rounded-lg px-2 py-1.5 text-[10px] text-text-primary font-mono"
                      aria-label="Color de relleno (hexadecimal)"
                    />
                  </div>
                </div>
              )}
              {(form.render_type === "circle" || form.render_type === "polygon") && (
                <div className="space-y-2">
                  <label className="text-[10px] text-text-secondary">Opacidad relleno</label>
                  <input
                    type="number"
                    min={0}
                    max={1}
                    step={0.05}
                    value={form.style_fill_opacity}
                    onChange={(e) => setForm((f) => ({ ...f, style_fill_opacity: Number(e.target.value) }))}
                    className="w-full bg-card-primary border border-border rounded-lg px-2 py-1.5 text-[10px] text-text-primary"
                    aria-label="Opacidad de relleno"
                  />
                </div>
              )}
              {(form.render_type === "polyline" || form.render_type === "polygon") && (
                <div className="space-y-2">
                  <label className="text-[10px] text-text-secondary">Grosor</label>
                  <input
                    type="number"
                    min={1}
                    max={20}
                    value={form.style_weight}
                    onChange={(e) => setForm((f) => ({ ...f, style_weight: Number(e.target.value) }))}
                    className="w-full bg-card-primary border border-border rounded-lg px-2 py-1.5 text-[10px] text-text-primary"
                    aria-label="Grosor de línea"
                  />
                </div>
              )}
              {(form.render_type === "circle" || form.render_type === "circle_marker") && (
                <div className="space-y-2">
                  <label className="text-[10px] text-text-secondary">
                    {form.render_type === "circle" ? "Radio (m)" : "Tamaño (px)"}
                  </label>
                  <input
                    type="number"
                    min={1}
                    value={form.style_radius}
                    onChange={(e) => setForm((f) => ({ ...f, style_radius: Number(e.target.value) }))}
                    className="w-full bg-card-primary border border-border rounded-lg px-2 py-1.5 text-[10px] text-text-primary"
                    aria-label="Radio o tamaño"
                  />
                </div>
              )}
              {form.render_type === "marker" && (
                <div className="space-y-2">
                  <label className="text-[10px] text-text-secondary">Ícono (emoji)</label>
                  <input
                    value={form.style_icon}
                    onChange={(e) => setForm((f) => ({ ...f, style_icon: e.target.value }))}
                    placeholder="📍"
                    className="w-full bg-card-primary border border-border rounded-lg px-2 py-1.5 text-[10px] text-text-primary"
                    aria-label="Ícono emoji del marcador"
                  />
                </div>
              )}
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div className="space-y-2">
              <label className="text-[10px] font-semibold text-text-secondary uppercase tracking-wider">Endpoint de datos</label>
              <input
                value={form.source_endpoint}
                onChange={(e) => setForm((f) => ({ ...f, source_endpoint: e.target.value }))}
                placeholder="/api/endpoint"
                className="w-full bg-card-primary border border-border rounded-lg px-3 py-1.5 text-xs text-text-primary placeholder:text-text-secondary/50"
                aria-label="Endpoint de datos"
              />
            </div>
            <div className="flex items-end pb-1">
              <label className="flex items-center gap-2 cursor-pointer">
                <input
                  type="checkbox"
                  checked={form.enabled_by_default}
                  onChange={(e) => setForm((f) => ({ ...f, enabled_by_default: e.target.checked }))}
                  className="w-3.5 h-3.5 rounded border-border bg-card-primary text-blue-600"
                  aria-label="Activa por defecto"
                />
                <span className="text-[10px] font-semibold text-text-secondary uppercase tracking-wider">Activa por defecto</span>
              </label>
            </div>
          </div>

          <div className="flex gap-2">
            {editingId && (
              <button
                onClick={resetForm}
                className="px-4 py-1.5 text-xs text-text-secondary hover:text-text-primary transition-colors"
              >
                Cancelar edición
              </button>
            )}
            <button
              onClick={handleSave}
              disabled={saving || !form.name.trim() || (!editingId && !form.id.trim())}
              className="flex items-center gap-1.5 px-4 py-1.5 text-xs font-medium text-white bg-blue-600 rounded-lg hover:bg-blue-700 disabled:opacity-50 transition-colors"
            >
              <Plus className="w-3.5 h-3.5" />
              {saving ? "Guardando..." : editingId ? "Actualizar capa" : "Crear capa"}
            </button>
          </div>

          <div className="border-t border-border pt-4">
            <h3 className="text-[10px] font-semibold text-text-secondary uppercase tracking-wider mb-2">
              Capas existentes ({layers.length})
            </h3>
            <div className="space-y-1 max-h-48 overflow-y-auto">
              {layers.map((layer) => (
                <div
                  key={layer.id}
                  className={cn(
                    "flex items-center justify-between px-3 py-2 rounded-lg text-xs transition-colors",
                    editingId === layer.id ? "bg-blue-600/10 ring-1 ring-blue-600/30" : "hover:bg-card-primary"
                  )}
                >
                  <div className="flex items-center gap-2 min-w-0">
                    <span className="text-text-secondary shrink-0 font-mono text-[10px]">{layer.order}</span>
                    <span className="text-text-primary truncate">{layer.name}</span>
                    <span className="text-text-secondary/50 text-[10px] hidden sm:inline">{layer.id}</span>
                  </div>
                  <div className="flex items-center gap-1 shrink-0">
                    <button
                      onClick={() => setItemsManagerLayer(layer)}
                      className="p-1 text-text-secondary hover:text-green-400 transition-colors"
                      aria-label={`Administrar items de ${layer.name}`}
                    >
                      <ListTree className="w-3.5 h-3.5" />
                    </button>
                    <button
                      onClick={() => startEdit(layer)}
                      className="p-1 text-text-secondary hover:text-blue-400 transition-colors"
                      aria-label={`Editar capa ${layer.name}`}
                    >
                      <Pencil className="w-3.5 h-3.5" />
                    </button>
                    <button
                      onClick={() => handleDelete(layer.id)}
                      className="p-1 text-text-secondary hover:text-red-400 transition-colors"
                      aria-label={`Eliminar capa ${layer.name}`}
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
      <LayerItemsManager
        open={itemsManagerLayer != null}
        layer={itemsManagerLayer}
        onClose={() => setItemsManagerLayer(null)}
      />
    </div>
  )
}