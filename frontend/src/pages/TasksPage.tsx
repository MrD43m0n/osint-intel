import { useState, useEffect, useCallback } from "react"
import { STATUS_BADGE } from "../types/status"
import { tasksService } from "../services/tasks.service"
import type { Task } from "../services/tasks.service"
import { Loader2, Plus, X, AlertTriangle, UserCheck, Trash2, RotateCcw, Pencil } from "lucide-react"
import { resourcesService } from "../services/resources.service"
import type { Resource } from "../services/resources.service"
import { useCanMutate } from "../utils/roles"

export function TasksPage() {
  const [tasks, setTasks] = useState<Task[]>([])
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [filterStatus, setFilterStatus] = useState("")
  const [filterPriority, setFilterPriority] = useState("")
  const [showCreate, setShowCreate] = useState(false)
  const [creating, setCreating] = useState(false)
  const [createError, setCreateError] = useState<string | null>(null)
  const [availableResources, setAvailableResources] = useState<Resource[]>([])
  const [showDeleted, setShowDeleted] = useState(false)
  const [editingId, setEditingId] = useState<string | null>(null)
  const canMutate = useCanMutate()
  const [form, setForm] = useState({
    incident_id: "", title: "", description: "", priority: "media", assigned_to: "",
  })

  useEffect(() => {
    if (showCreate) {
      const now = new Date()
      const dd = String(now.getDate()).padStart(2, "0")
      const mm = String(now.getMonth() + 1).padStart(2, "0")
      const yy = String(now.getFullYear()).slice(-2)
      const nextNum = tasks.length + 1
      setForm((prev) => ({ ...prev, incident_id: `T${nextNum}-${dd}${mm}${yy}`, assigned_to: "" }))
      resourcesService.list({ status: "disponible" }).then(setAvailableResources).catch(() => setAvailableResources([]))
    }
  }, [showCreate])

  const fetchTasks = useCallback(async () => {
    setIsLoading(true)
    setError(null)
    try {
      const result = await tasksService.list({
        status: filterStatus || undefined,
        priority: filterPriority || undefined,
        include_deleted: showDeleted || undefined,
      })
      setTasks(result)
    } catch (e) {
      setError((e as { detail?: string }).detail || "Error al cargar tareas")
    } finally {
      setIsLoading(false)
    }
  }, [filterStatus, filterPriority, showDeleted])

  useEffect(() => { fetchTasks() }, [fetchTasks])

  const handleComplete = async (id: string) => {
    try {
      await tasksService.complete(id)
      fetchTasks()
    } catch { /* ignore */ }
  }

  const handleCancel = async (id: string) => {
    try {
      await tasksService.setStatus(id, "cancelada")
      fetchTasks()
    } catch { /* ignore */ }
  }

  const handleDelete = async (t: Task) => {
    if (!window.confirm(`¿Eliminar la tarea "${t.title}"? Puedes restaurarla desde la papelera.`)) return
    try {
      await tasksService.remove(t.id)
      fetchTasks()
    } catch { /* ignore */ }
  }

  const handleRestore = async (t: Task) => {
    try {
      await tasksService.restore(t.id)
      fetchTasks()
    } catch { /* ignore */ }
  }

  const handleEdit = (t: Task) => {
    setEditingId(t.id)
    setShowCreate(true)
    setForm({
      incident_id: t.incident_id,
      title: t.title,
      description: t.description || "",
      priority: t.priority,
      assigned_to: t.assigned_to || "",
    })
    resourcesService.list({ status: "disponible" }).then(setAvailableResources).catch(() => setAvailableResources([]))
  }

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault()
    setCreateError(null)
    setCreating(true)
    try {
      const payload = {
        incident_id: form.incident_id,
        title: form.title,
        description: form.description || undefined,
        priority: form.priority,
        assigned_to: form.assigned_to || undefined,
      }
      if (editingId) {
        await tasksService.update(editingId, payload)
      } else {
        await tasksService.create(payload)
      }
      setShowCreate(false)
      setEditingId(null)
      setCreateError(null)
      setForm({ incident_id: "", title: "", description: "", priority: "media", assigned_to: "" })
      fetchTasks()
    } catch (e) {
      const msg = e && typeof e === "object" && "detail" in e
        ? (e as { detail: string }).detail
        : "Error al crear tarea"
      setCreateError(msg)
    } finally {
      setCreating(false)
    }
  }

  const badge = (s: string) => STATUS_BADGE[s] || { label: s, colors: "bg-gray-500/20 text-gray-400" }

  return (
    <div className="flex flex-col h-full gap-4">
      <div className="flex items-center justify-between">
        <h2 className="text-lg font-bold text-text-primary uppercase tracking-wider">Tareas Operacionales</h2>
        <button
          onClick={() => { setShowCreate(!showCreate); setCreateError(null) }}
          disabled={!canMutate}
          title={canMutate ? undefined : "Se requiere rol analyst o superior"}
          className="flex items-center gap-1.5 px-3 py-1.5 bg-blue-600 text-white rounded-lg text-sm hover:bg-blue-700 transition-colors disabled:opacity-40 disabled:cursor-not-allowed"
        >
          <Plus className="w-4 h-4" />
          Nueva Tarea
        </button>
      </div>

      {error && (
        <div className="flex items-center gap-2 bg-red-500/10 border border-red-500/20 rounded-xl px-4 py-2 text-sm text-red-400">
          <AlertTriangle className="w-4 h-4 shrink-0" />
          {error}
        </div>
      )}

      <div className="flex gap-3 items-center flex-wrap bg-card-primary p-4 rounded-xl border border-border">
        <select aria-label="Filtrar por estado" value={filterStatus} onChange={(e) => setFilterStatus(e.target.value)}
          className="bg-bg-primary text-text-primary border border-border rounded-lg px-3 py-1.5 text-sm">
          <option value="">Todos los estados</option>
          <option value="pendiente">Pendiente</option>
          <option value="en_progreso">En progreso</option>
          <option value="completada">Completada</option>
          <option value="cancelada">Cancelada</option>
        </select>
        <select aria-label="Filtrar por prioridad" value={filterPriority} onChange={(e) => setFilterPriority(e.target.value)}
          className="bg-bg-primary text-text-primary border border-border rounded-lg px-3 py-1.5 text-sm">
          <option value="">Todas las prioridades</option>
          <option value="alta">Alta</option>
          <option value="media">Media</option>
          <option value="baja">Baja</option>
        </select>
        <label className="flex items-center gap-2 text-xs text-text-secondary cursor-pointer select-none">
          <input
            type="checkbox"
            checked={showDeleted}
            onChange={(e) => setShowDeleted(e.target.checked)}
            className="accent-red-500"
          />
          Ver eliminadas
        </label>
        <span className="text-xs text-text-secondary ml-auto">
          {isLoading ? <Loader2 className="w-3 h-3 animate-spin inline" /> : `${tasks.length} tareas`}
        </span>
      </div>

      {/* Create / Edit Form */}
      {showCreate && (
        <form onSubmit={handleCreate} className="bg-card-primary border border-border rounded-xl p-4 space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold text-text-primary">
              {editingId ? "Editar Tarea" : "Nueva Tarea"}
            </h3>
            <button type="button" onClick={() => { setShowCreate(false); setEditingId(null); setCreateError(null) }} aria-label="Cerrar formulario" className="text-text-secondary hover:text-text-primary">
              <X className="w-4 h-4" />
            </button>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            <input value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} placeholder="Título" required aria-label="Título de la tarea"
              className="col-span-2 bg-bg-primary border border-border rounded-lg px-3 py-2 text-sm text-text-primary outline-none focus:border-blue-500/50" />
            <textarea value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} placeholder="Descripción" aria-label="Descripción de la tarea"
              className="col-span-2 bg-bg-primary border border-border rounded-lg px-3 py-2 text-sm text-text-primary outline-none focus:border-blue-500/50 h-20 resize-none" />
            <input value={form.incident_id} readOnly={!editingId} placeholder="ID del Incidente" required aria-label="ID del incidente"
              className="bg-bg-primary border border-blue-500/30 rounded-lg px-3 py-2 text-sm text-text-primary font-mono outline-none cursor-default" />
            <div className="relative">
              <select value={form.assigned_to} onChange={(e) => setForm({ ...form, assigned_to: e.target.value })} aria-label="Asignar a recurso"
                className="w-full bg-bg-primary border border-border rounded-lg px-3 py-2 text-sm text-text-primary outline-none focus:border-blue-500/50 appearance-none cursor-pointer">
                <option value="">Sin asignar</option>
                {availableResources.map((r) => (
                  <option key={r.id} value={r.call_sign || r.name}>
                    {r.call_sign || "—"} · {r.name} ({r.unit_type}){r.operator_name ? ` — ${r.operator_name}` : ""}
                  </option>
                ))}
              </select>
              <UserCheck className="absolute right-2.5 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-text-secondary pointer-events-none" />
              {availableResources.length === 0 && (
                <p className="text-[10px] text-yellow-500 mt-1">No hay recursos disponibles</p>
              )}
            </div>
            <select value={form.priority} onChange={(e) => setForm({ ...form, priority: e.target.value })} aria-label="Prioridad de la tarea"
              className="bg-bg-primary border border-border rounded-lg px-3 py-2 text-sm text-text-primary outline-none focus:border-blue-500/50">
              <option value="alta">Alta</option>
              <option value="media">Media</option>
              <option value="baja">Baja</option>
            </select>
          </div>
          {createError && (
            <div className="flex items-center gap-2 bg-red-500/10 border border-red-500/20 rounded-lg px-3 py-2 text-xs text-red-400">
              <AlertTriangle className="w-3.5 h-3.5 shrink-0" />
              {createError}
            </div>
          )}
          <div className="flex gap-2 justify-end">
            <button type="button" onClick={() => { setShowCreate(false); setEditingId(null); setCreateError(null) }}
              className="px-3 py-1.5 text-sm text-text-secondary hover:text-text-primary">Cancelar</button>
            <button type="submit" disabled={creating}
              className="px-4 py-1.5 bg-blue-600 text-white rounded-lg text-sm hover:bg-blue-700 disabled:opacity-50 transition-colors">
              {creating ? "Guardando..." : editingId ? "Guardar Cambios" : "Crear Tarea"}
            </button>
          </div>
        </form>
      )}

      <div className="flex-1 overflow-y-auto space-y-2">
        {tasks.length === 0 && !isLoading && (
          <div className="text-center text-text-secondary py-12">No hay tareas registradas</div>
        )}
        {tasks.map((t) => (
          <div key={t.id} className={`bg-card-primary rounded-xl border p-4 ${t.deleted_at ? "border-red-500/30 opacity-70" : "border-border"}`}>
            <div className="flex items-start justify-between">
              <div className="flex-1">
                <div className="flex items-center gap-2 flex-wrap">
                  <span className="text-sm font-semibold text-text-primary">{t.title}</span>
                  <span className={`text-[9px] px-1.5 py-0.5 rounded-full ${badge(t.priority).colors}`}>{badge(t.priority).label}</span>
                  <span className={`text-[9px] px-1.5 py-0.5 rounded-full ${badge(t.status).colors}`}>{badge(t.status).label}</span>
                </div>
                {t.description && <p className="text-xs text-text-secondary mt-1">{t.description}</p>}
                <div className="flex items-center gap-3 mt-2 text-[10px] text-text-secondary flex-wrap">
                  {t.assigned_to && <span>Asignado a: {t.assigned_to}</span>}
                  {t.created_by && <span>Creado por: {t.created_by}</span>}
                  <span>Incidente: {t.incident_id}</span>
                  <span>{new Date(t.created_at).toLocaleString()}</span>
                </div>
              </div>
              <div className="flex gap-1 ml-4 shrink-0 flex-wrap justify-end">
                {!canMutate ? (
                  <span className="text-[10px] text-text-secondary">Solo lectura</span>
                ) : t.deleted_at ? (
                  <button onClick={() => handleRestore(t)}
                    className="flex items-center gap-1 px-3 py-1 text-[10px] bg-green-600/20 text-green-400 rounded-lg hover:bg-green-600/30 transition-colors">
                    <RotateCcw className="w-3 h-3" />
                    Restaurar
                  </button>
                ) : (
                  <>
                    {t.status !== "completada" && t.status !== "cancelada" && (
                      <>
                        <button onClick={() => handleComplete(t.id)}
                          className="px-3 py-1 text-[10px] bg-green-600/20 text-green-400 rounded-lg hover:bg-green-600/30 transition-colors">
                          Completar
                        </button>
                        <button onClick={() => handleCancel(t.id)}
                          className="px-3 py-1 text-[10px] bg-orange-600/20 text-orange-400 rounded-lg hover:bg-orange-600/30 transition-colors">
                          Cancelar
                        </button>
                      </>
                    )}
                    <button onClick={() => handleEdit(t)}
                      aria-label={`Editar ${t.title}`}
                      className="flex items-center gap-1 px-3 py-1 text-[10px] bg-amber-600/20 text-amber-400 rounded-lg hover:bg-amber-600/30 transition-colors">
                      <Pencil className="w-3 h-3" />
                      Editar
                    </button>
                    <button onClick={() => handleDelete(t)}
                      aria-label={`Eliminar ${t.title}`}
                      className="flex items-center gap-1 px-3 py-1 text-[10px] bg-red-600/20 text-red-400 rounded-lg hover:bg-red-600/30 transition-colors">
                      <Trash2 className="w-3 h-3" />
                      Eliminar
                    </button>
                  </>
                )}
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
