import { useState, useEffect } from "react"
import { useResourceStore } from "../store/useResourceStore"
import { useCopStore } from "../store/useCopStore"
import { STATUS_BADGE } from "../types/status"
import type { Resource } from "../services/resources.service"
import { Loader2, Plus, X, MapPin, AlertTriangle, CheckSquare, Pencil, Trash2, RotateCcw } from "lucide-react"
import { useCanMutate } from "../utils/roles"

export function ResourcesPage() {
  const {
    resources, isLoading, error, fetchResources, setFilter, filters,
    createResource, updateResource, deleteResource, restoreResource, assignResource,
  } = useResourceStore()
  const { incidents } = useCopStore()
  const canMutate = useCanMutate()

  const [showCreate, setShowCreate] = useState(false)
  const [showAssign, setShowAssign] = useState<string | null>(null)
  const [editingId, setEditingId] = useState<string | null>(null)
  const [form, setForm] = useState({
    name: "", unit_type: "patrulla", call_sign: "",
    status: "disponible", region: "", operator_name: "", operator_contact: "",
    capacity: "", equipment: "",
  })

  useEffect(() => {
    fetchResources()
  }, [filters])

  const EMPTY_FORM = {
    name: "", unit_type: "patrulla", call_sign: "",
    status: "disponible", region: "", operator_name: "", operator_contact: "",
    capacity: "", equipment: "",
  }

  const payloadFromForm = () => ({
    name: form.name,
    unit_type: form.unit_type,
    call_sign: form.call_sign || undefined,
    status: form.status,
    region: form.region || undefined,
    operator_name: form.operator_name || undefined,
    operator_contact: form.operator_contact || undefined,
    capacity: form.capacity || undefined,
    equipment: form.equipment ? form.equipment.split(",").map(s => s.trim()).filter(Boolean) : [],
  })

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    const ok = editingId
      ? await updateResource(editingId, payloadFromForm())
      : await createResource(payloadFromForm())
    if (ok) {
      setShowCreate(false)
      setEditingId(null)
      setForm(EMPTY_FORM)
    }
  }

  const handleEdit = (r: Resource) => {
    setEditingId(r.id)
    setShowCreate(true)
    setForm({
      name: r.name,
      unit_type: r.unit_type,
      call_sign: r.call_sign || "",
      status: r.status,
      region: r.region || "",
      operator_name: r.operator_name || "",
      operator_contact: r.operator_contact || "",
      capacity: r.capacity || "",
      equipment: (r.equipment || []).join(", "),
    })
  }

  const handleDelete = async (r: Resource) => {
    if (!window.confirm(`¿Eliminar "${r.name}"? Puedes restaurarlo desde la papelera.`)) return
    await deleteResource(r.id)
  }

  const handleRestore = async (r: Resource) => {
    await restoreResource(r.id)
  }

  const handleAssign = async (resourceId: string) => {
    if (!showAssign) return
    const ok = await assignResource(resourceId, showAssign)
    if (ok) setShowAssign(null)
  }

  const badge = (s: string) => STATUS_BADGE[s] || { label: s, colors: "bg-gray-500/20 text-gray-400" }

  return (
    <div className="flex flex-col h-full gap-4">
      <div className="flex items-center justify-between">
        <h2 className="text-lg font-bold text-text-primary uppercase tracking-wider">Gestión de Recursos</h2>
        <button
          onClick={() => setShowCreate(!showCreate)}
          disabled={!canMutate}
          title={canMutate ? undefined : "Se requiere rol analyst o superior"}
          className="flex items-center gap-1.5 px-3 py-1.5 bg-blue-600 text-white rounded-lg text-sm hover:bg-blue-700 transition-colors disabled:opacity-40 disabled:cursor-not-allowed"
        >
          <Plus className="w-4 h-4" />
          Nuevo Recurso
        </button>
      </div>

      {/* Error */}
      {error && (
        <div className="flex items-center gap-2 bg-red-500/10 border border-red-500/20 rounded-xl px-4 py-2 text-sm text-red-400">
          <AlertTriangle className="w-4 h-4 shrink-0" />
          {error}
        </div>
      )}

      {/* Filters */}
      <div className="flex gap-3 items-center flex-wrap bg-card-primary p-4 rounded-xl border border-border">
        <select
          value={filters.status}
          onChange={(e) => setFilter("status", e.target.value)}
          aria-label="Filtrar por estado"
          className="bg-bg-primary text-text-primary border border-border rounded-lg px-3 py-1.5 text-sm"
        >
          <option value="">Todos los estados</option>
          <option value="disponible">Disponible</option>
          <option value="asignado">Asignado</option>
          <option value="en_ruta">En ruta</option>
          <option value="fuera_servicio">Fuera de servicio</option>
        </select>
        <select
          value={filters.unitType}
          onChange={(e) => setFilter("unitType", e.target.value)}
          aria-label="Filtrar por tipo de unidad"
          className="bg-bg-primary text-text-primary border border-border rounded-lg px-3 py-1.5 text-sm"
        >
          <option value="">Todos los tipos</option>
          <option value="patrulla">Patrulla</option>
          <option value="brigada">Brigada</option>
          <option value="dron">Dron</option>
          <option value="vehiculo">Vehículo</option>
          <option value="convoy">Convoy</option>
          <option value="equipo_medico">Equipo Médico</option>
        </select>
        <input
          value={filters.search}
          onChange={(e) => setFilter("search", e.target.value)}
          placeholder="Buscar recurso..."
          aria-label="Buscar recurso"
          className="bg-bg-primary text-text-primary border border-border rounded-lg px-3 py-1.5 text-sm flex-1 max-w-xs"
        />
        <label className="flex items-center gap-2 text-xs text-text-secondary cursor-pointer select-none">
          <input
            type="checkbox"
            checked={filters.showDeleted}
            onChange={(e) => setFilter("showDeleted", e.target.checked)}
            className="accent-red-500"
          />
          Ver eliminados
        </label>
        <span className="text-xs text-text-secondary ml-auto">
          {isLoading ? <Loader2 className="w-3 h-3 animate-spin inline" /> : `${resources.length} recursos`}
        </span>
      </div>

      {/* Create / Edit Form */}
      {showCreate && (
        <form onSubmit={handleSubmit} className="bg-card-primary border border-border rounded-xl p-4 space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold text-text-primary">
              {editingId ? "Editar Recurso" : "Nuevo Recurso"}
            </h3>
            <button type="button" onClick={() => { setShowCreate(false); setEditingId(null) }} aria-label="Cerrar formulario" className="text-text-secondary hover:text-text-primary">
              <X className="w-4 h-4" />
            </button>
          </div>
          <div className="grid grid-cols-2 md:grid-cols-3 gap-3">
            <input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} placeholder="Nombre" required aria-label="Nombre del recurso"
              className="bg-bg-primary border border-border rounded-lg px-3 py-2 text-sm text-text-primary outline-none focus:border-blue-500/50" />
            <select value={form.unit_type} onChange={(e) => setForm({ ...form, unit_type: e.target.value })} aria-label="Tipo de unidad"
              className="bg-bg-primary border border-border rounded-lg px-3 py-2 text-sm text-text-primary outline-none focus:border-blue-500/50">
              <option value="patrulla">Patrulla</option>
              <option value="brigada">Brigada</option>
              <option value="dron">Dron</option>
              <option value="vehiculo">Vehículo</option>
              <option value="convoy">Convoy</option>
              <option value="equipo_medico">Equipo Médico</option>
            </select>
            <input value={form.call_sign} onChange={(e) => setForm({ ...form, call_sign: e.target.value })} placeholder="Callsign" aria-label="Indicativo (callsign)"
              className="bg-bg-primary border border-border rounded-lg px-3 py-2 text-sm text-text-primary outline-none focus:border-blue-500/50" />
            <input value={form.region} onChange={(e) => setForm({ ...form, region: e.target.value })} placeholder="Región" aria-label="Región"
              className="bg-bg-primary border border-border rounded-lg px-3 py-2 text-sm text-text-primary outline-none focus:border-blue-500/50" />
            <input value={form.operator_name} onChange={(e) => setForm({ ...form, operator_name: e.target.value })} placeholder="Operador" aria-label="Nombre del operador"
              className="bg-bg-primary border border-border rounded-lg px-3 py-2 text-sm text-text-primary outline-none focus:border-blue-500/50" />
            <input value={form.operator_contact} onChange={(e) => setForm({ ...form, operator_contact: e.target.value })} placeholder="Contacto" aria-label="Contacto del operador"
              className="bg-bg-primary border border-border rounded-lg px-3 py-2 text-sm text-text-primary outline-none focus:border-blue-500/50" />
            <input value={form.capacity} onChange={(e) => setForm({ ...form, capacity: e.target.value })} placeholder="Capacidad" aria-label="Capacidad"
              className="bg-bg-primary border border-border rounded-lg px-3 py-2 text-sm text-text-primary outline-none focus:border-blue-500/50" />
            <input value={form.equipment} onChange={(e) => setForm({ ...form, equipment: e.target.value })} placeholder="Equipamiento (separado por coma)" aria-label="Equipamiento"
              className="col-span-2 bg-bg-primary border border-border rounded-lg px-3 py-2 text-sm text-text-primary outline-none focus:border-blue-500/50" />
          </div>
          <div className="flex gap-2 justify-end">
            <button type="button" onClick={() => { setShowCreate(false); setEditingId(null); setForm(EMPTY_FORM) }}
              className="px-3 py-1.5 text-sm text-text-secondary hover:text-text-primary">Cancelar</button>
            <button type="submit"
              className="px-4 py-1.5 bg-blue-600 text-white rounded-lg text-sm hover:bg-blue-700">
              {editingId ? "Guardar Cambios" : "Crear Recurso"}
            </button>
          </div>
        </form>
      )}

      {/* List */}
      <div className="flex-1 overflow-y-auto">
        {resources.length === 0 && !isLoading && (
          <div className="text-center text-text-secondary py-12">No hay recursos registrados</div>
        )}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
          {resources.map((r) => (
            <div key={r.id} className={`bg-card-primary rounded-xl border p-4 ${r.deleted_at ? "border-red-500/30 opacity-70" : "border-border"}`}>
              <div className="flex items-center justify-between mb-2 gap-2">
                <span className="text-sm font-semibold text-text-primary">{r.name}</span>
                <span className={`text-[10px] px-2 py-0.5 rounded-full shrink-0 ${badge(r.status).colors}`}>{badge(r.status).label}</span>
              </div>
              {r.deleted_at && (
                <div className="mb-2 flex items-center gap-1.5 text-[10px] text-red-400 bg-red-500/10 rounded px-2 py-1">
                  <Trash2 className="w-3 h-3" />
                  Eliminado — recuperable desde papelera
                </div>
              )}
              <div className="space-y-1 text-xs text-text-secondary">
                <div className="flex justify-between"><span>Tipo:</span><span className="text-text-primary">{r.unit_type}</span></div>
                {r.call_sign && <div className="flex justify-between"><span>Callsign:</span><span className="text-text-primary">{r.call_sign}</span></div>}
                {r.region && <div className="flex justify-between"><span>Región:</span><span className="text-text-primary">{r.region}</span></div>}
                {r.operator_name && <div className="flex justify-between"><span>Operador:</span><span className="text-text-primary">{r.operator_name}</span></div>}
                {r.eta_minutes != null && <div className="flex justify-between"><span>ETA:</span><span className="text-text-primary">{r.eta_minutes} min</span></div>}
                {r.assigned_incident_id && (
                  <div className="flex justify-between"><span>Asignado a:</span><span className="text-blue-400">{r.assigned_incident_id.slice(0, 8)}...</span></div>
                )}
                {r.equipment?.length > 0 && (
                  <div className="mt-2">
                    <span className="text-text-secondary">Equipamiento:</span>
                    <div className="flex flex-wrap gap-1 mt-1">
                      {r.equipment.map((eq, j) => (
                        <span key={j} className="text-[9px] px-1.5 py-0.5 rounded bg-blue-500/10 text-blue-400">{eq}</span>
                      ))}
                    </div>
                  </div>
                )}
                {r.status === "asignado" && (
                  <div className="mt-2 flex items-center gap-1.5 text-[10px] text-yellow-400 bg-yellow-500/10 rounded px-2 py-1">
                    <CheckSquare className="w-3 h-3" />
                    Ocupado — asignado a una tarea
                  </div>
                )}
              </div>
              <div className="mt-3 flex gap-1 border-t border-border pt-3">
                {!canMutate ? (
                  <span className="text-[10px] text-text-secondary">Solo lectura</span>
                ) : r.deleted_at ? (
                  <button
                    onClick={() => handleRestore(r)}
                    className="flex items-center gap-1 text-[10px] px-2 py-1 bg-green-600/20 text-green-400 rounded hover:bg-green-600/30"
                  >
                    <RotateCcw className="w-3 h-3" />
                    Restaurar
                  </button>
                ) : (
                  <>
                    <button
                      onClick={() => handleEdit(r)}
                      aria-label={`Editar ${r.name}`}
                      className="flex items-center gap-1 text-[10px] px-2 py-1 bg-amber-600/20 text-amber-400 rounded hover:bg-amber-600/30"
                    >
                      <Pencil className="w-3 h-3" />
                      Editar
                    </button>
                    <button
                      onClick={() => handleDelete(r)}
                      aria-label={`Eliminar ${r.name}`}
                      className="flex items-center gap-1 text-[10px] px-2 py-1 bg-red-600/20 text-red-400 rounded hover:bg-red-600/30"
                    >
                      <Trash2 className="w-3 h-3" />
                      Eliminar
                    </button>
                  </>
                )}
              </div>
              {canMutate && r.status === "disponible" && !r.deleted_at && (
                <div className="mt-3 flex gap-1">
                  {showAssign === r.id ? (
                    <div className="flex gap-1 w-full">
                      <select
                        onChange={(e) => setShowAssign(e.target.value)}
                        className="flex-1 bg-bg-primary border border-border rounded px-2 py-1 text-[10px] text-text-primary"
                        value=""
                        aria-label="Seleccionar incidente"
                      >
                        <option value="">Seleccionar incidente</option>
                        {incidents.filter((i) => i.status !== "cerrado" && i.status !== "descartado").map((i) => (
                          <option key={i.id} value={i.id}>{i.title.slice(0, 40)}</option>
                        ))}
                      </select>
                      <button onClick={() => handleAssign(r.id)} className="text-[10px] px-2 py-1 bg-green-600/20 text-green-400 rounded">
                        Asignar
                      </button>
                      <button onClick={() => setShowAssign(null)} aria-label="Cancelar asignación" className="text-[10px] px-2 py-1 bg-gray-600/20 text-gray-400 rounded">X</button>
                    </div>
                  ) : (
                    <button
                      onClick={() => setShowAssign(r.id)}
                      className="flex items-center gap-1 text-[10px] px-2 py-1 bg-blue-600/20 text-blue-400 rounded hover:bg-blue-600/30"
                    >
                      <MapPin className="w-3 h-3" />
                      Asignar a Incidente
                    </button>
                  )}
                </div>
              )}
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}
