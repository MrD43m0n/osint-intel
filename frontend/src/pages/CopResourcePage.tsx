import { useCallback, useEffect, useMemo, useState } from "react"
import { Pencil, Plus, RotateCcw, Trash2, X } from "lucide-react"
import {
  alertsService,
  correlationGroupsService,
  recommendationsService,
  routeImpactsService,
} from "../services/copCrud.service"

import type { CrudRow } from "../services/copCrud.service"
import { useCanMutate } from "../utils/roles"

export interface FieldConfig {
  key: string
  label: string
  type: "text" | "textarea" | "number" | "select" | "bool" | "list"
  required?: boolean
  options?: string[]
  step?: string
  hint?: string
}

export interface CrudService {
  list: (includeDeleted: boolean) => Promise<CrudRow[]>
  create: (d: Record<string, unknown>) => Promise<unknown>
  update: (id: string | number, d: Record<string, unknown>) => Promise<unknown>
  remove: (id: string | number) => Promise<unknown>
  restore: (id: string | number) => Promise<unknown>
}

export interface ResourceConfig {
  key: string
  title: string
  singular: string
  icon: string
  service: CrudService
  fields: FieldConfig[]
  columns: { key: string; label: string; render?: (row: CrudRow) => React.ReactNode }[]
  defaults: Record<string, unknown>
  /** filtros de negocio que se pasan al list */
  listOptions?: { requiresIncidentId?: boolean }
}

const INPUT =
  "w-full bg-bg-primary border border-border rounded-lg px-3 py-2 text-sm text-text-primary placeholder-text-secondary focus:outline-none focus:border-blue-500"

function toFormValue(f: FieldConfig, v: unknown): unknown {
  if (f.type === "list") return Array.isArray(v) ? v.join(", ") : (v ?? "")
  if (f.type === "bool") return Boolean(v)
  return v ?? ""
}

function fromFormValue(f: FieldConfig, v: unknown): unknown {
  if (f.type === "list")
    return String(v)
      .split(",")
      .map((s) => s.trim())
      .filter(Boolean)
  if (f.type === "number") return v === "" || v === undefined ? null : Number(v)
  if (f.type === "bool") return Boolean(v)
  return v === "" ? null : v
}

export function CopResourcePage({ config }: { config: ResourceConfig }) {
  const { service, fields, columns } = config
  const canMutate = useCanMutate()
  const [rows, setRows] = useState<CrudRow[]>([])
  const [loading, setLoading] = useState(true)
  const [showDeleted, setShowDeleted] = useState(false)
  const [search, setSearch] = useState("")
  const [editing, setEditing] = useState<CrudRow | null>(null)
  const [creating, setCreating] = useState(false)
  const [form, setForm] = useState<Record<string, unknown>>({})
  const [error, setError] = useState<string | null>(null)
  const [saving, setSaving] = useState(false)

  const load = useCallback(async () => {
    setLoading(true)
    try {
      setRows(await service.list(showDeleted))
      setError(null)
    } catch (e) {
      setError(e instanceof Error ? e.message : "Error al cargar")
    } finally {
      setLoading(false)
    }
  }, [service, showDeleted])

  useEffect(() => {
    void load()
  }, [load])

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase()
    if (!q) return rows
    return rows.filter((r) =>
      columns.some((c) => String(r[c.key] ?? "").toLowerCase().includes(q)),
    )
  }, [rows, search, columns])

  function openCreate() {
    setForm({ ...config.defaults })
    setEditing(null)
    setCreating(true)
    setError(null)
  }

  function openEdit(row: CrudRow) {
    const next: Record<string, unknown> = {}
    for (const f of fields) next[f.key] = toFormValue(f, row[f.key])
    setForm(next)
    setEditing(row)
    setCreating(false)
    setError(null)
  }

  function closeModal() {
    setEditing(null)
    setCreating(false)
    setError(null)
  }

  async function submit() {
    const missing = fields.filter((f) => f.required && !form[f.key])
    if (missing.length) {
      setError(`Campos obligatorios: ${missing.map((m) => m.label).join(", ")}`)
      return
    }
    const payload: Record<string, unknown> = {}
    for (const f of fields) payload[f.key] = fromFormValue(f, form[f.key])

    setSaving(true)
    try {
      if (editing) await service.update(editing.id, payload)
      else await service.create(payload)
      closeModal()
      await load()
    } catch (e) {
      setError(e instanceof Error ? e.message : "Error al guardar")
    } finally {
      setSaving(false)
    }
  }

  async function remove(row: CrudRow) {
    if (!confirm(`¿Eliminar ${config.singular} "${row[columns[0].key]}"?`)) return
    try {
      await service.remove(row.id)
      await load()
    } catch (e) {
      setError(e instanceof Error ? e.message : "Error al eliminar")
    }
  }

  async function restore(row: CrudRow) {
    try {
      await service.restore(row.id)
      await load()
    } catch (e) {
      setError(e instanceof Error ? e.message : "Error al restaurar")
    }
  }

  return (
    <div className="p-4 space-y-4">
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div>
          <h1 className="text-xl font-semibold text-text-primary">{config.title}</h1>
          <p className="text-xs text-text-secondary">
            {loading ? "Cargando..." : `${filtered.length} registro(s)`}
          </p>
        </div>
        <div className="flex items-center gap-2">
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Buscar..."
            className={`${INPUT} w-52`}
          />
          <label className="flex items-center gap-1.5 text-xs text-text-secondary cursor-pointer select-none">
            <input
              type="checkbox"
              checked={showDeleted}
              onChange={(e) => setShowDeleted(e.target.checked)}
              className="accent-blue-600"
            />
            Ver eliminados
          </label>
          <button
            onClick={openCreate}
            disabled={!canMutate}
            title={canMutate ? undefined : "Se requiere rol analyst o superior"}
            className="flex items-center gap-1.5 px-3 py-2 bg-blue-600 hover:bg-blue-700 disabled:opacity-40 disabled:cursor-not-allowed text-white text-sm rounded-lg transition-colors"
          >
            <Plus className="w-4 h-4" /> Nuevo
          </button>
        </div>
      </div>

      {error && (
        <div className="p-3 bg-red-500/10 border border-red-500/30 text-red-400 text-xs rounded-lg">
          {error}
        </div>
      )}

      <div className="bg-card-primary border border-border rounded-xl overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-bg-primary border-b border-border">
            <tr>
              {columns.map((c) => (
                <th key={c.key} className="px-3 py-2.5 text-left text-xs font-medium text-text-secondary">
                  {c.label}
                </th>
              ))}
              <th className="px-3 py-2.5 text-right text-xs font-medium text-text-secondary">
                Acciones
              </th>
            </tr>
          </thead>
          <tbody>
            {!loading && filtered.length === 0 && (
              <tr>
                <td colSpan={columns.length + 1} className="px-3 py-10 text-center text-text-secondary text-sm">
                  Sin registros
                </td>
              </tr>
            )}
            {filtered.map((row) => (
              <tr
                key={row.id}
                className={`border-b border-border/50 hover:bg-bg-primary/50 ${
                  row.deleted_at ? "opacity-50" : ""
                }`}
              >
                {columns.map((c) => (
                  <td key={c.key} className="px-3 py-2.5 text-text-primary">
                    {c.render ? c.render(row) : String(row[c.key] ?? "-")}
                  </td>
                ))}
                <td className="px-3 py-2.5">
                  <div className="flex items-center justify-end gap-1">
                    {!canMutate ? (
                      <span className="text-[11px] text-text-secondary">Solo lectura</span>
                    ) : row.deleted_at ? (
                      <button
                        onClick={() => void restore(row)}
                        title="Restaurar"
                        className="p-1.5 rounded text-green-400 hover:bg-green-500/10"
                      >
                        <RotateCcw className="w-3.5 h-3.5" />
                      </button>
                    ) : (
                      <>
                        <button
                          onClick={() => openEdit(row)}
                          title="Editar"
                          className="p-1.5 rounded text-text-secondary hover:text-blue-400 hover:bg-blue-500/10"
                        >
                          <Pencil className="w-3.5 h-3.5" />
                        </button>
                        <button
                          onClick={() => void remove(row)}
                          title="Eliminar"
                          className="p-1.5 rounded text-text-secondary hover:text-red-400 hover:bg-red-500/10"
                        >
                          <Trash2 className="w-3.5 h-3.5" />
                        </button>
                      </>
                    )}
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {(creating || editing) && (
        <div className="fixed inset-0 z-[1100] flex items-center justify-center bg-black/60 p-4">
          <div className="w-full max-w-lg bg-card-primary border border-border rounded-xl p-5 max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-sm font-semibold text-text-primary">
                {editing ? `Editar ${config.singular}` : `Nuevo ${config.singular}`}
              </h2>
              <button onClick={closeModal} className="text-text-secondary hover:text-text-primary">
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="space-y-3">
              {fields.map((f) => (
                <div key={f.key}>
                  <label className="block text-xs text-text-secondary mb-1">
                    {f.label}
                    {f.required && <span className="text-red-400 ml-0.5">*</span>}
                  </label>
                  {f.type === "textarea" ? (
                    <textarea
                      value={String(form[f.key] ?? "")}
                      onChange={(e) => setForm({ ...form, [f.key]: e.target.value })}
                      rows={3}
                      className={INPUT}
                    />
                  ) : f.type === "select" ? (
                    <select
                      value={String(form[f.key] ?? "")}
                      onChange={(e) => setForm({ ...form, [f.key]: e.target.value })}
                      className={INPUT}
                    >
                      <option value="">—</option>
                      {f.options?.map((o) => (
                        <option key={o} value={o}>
                          {o}
                        </option>
                      ))}
                    </select>
                  ) : f.type === "bool" ? (
                    <label className="flex items-center gap-2 text-sm text-text-primary cursor-pointer">
                      <input
                        type="checkbox"
                        checked={Boolean(form[f.key])}
                        onChange={(e) => setForm({ ...form, [f.key]: e.target.checked })}
                        className="accent-blue-600"
                      />
                      Sí
                    </label>
                  ) : (
                    <input
                      type={f.type === "number" ? "number" : "text"}
                      step={f.step}
                      value={String(form[f.key] ?? "")}
                      onChange={(e) => setForm({ ...form, [f.key]: e.target.value })}
                      className={INPUT}
                    />
                  )}
                  {f.hint && <p className="text-[10px] text-text-secondary mt-1">{f.hint}</p>}
                </div>
              ))}
            </div>

            {error && (
              <p className="mt-3 text-xs text-red-400 bg-red-500/10 border border-red-500/30 rounded p-2">
                {error}
              </p>
            )}

            <div className="flex justify-end gap-2 mt-5">
              <button
                onClick={closeModal}
                className="px-3 py-2 text-sm text-text-secondary border border-border rounded-lg hover:bg-bg-primary"
              >
                Cancelar
              </button>
              <button
                onClick={() => void submit()}
                disabled={saving}
                className="px-3 py-2 text-sm bg-blue-600 hover:bg-blue-700 disabled:opacity-50 text-white rounded-lg"
              >
                {saving ? "Guardando..." : "Guardar"}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

/* ── Configuraciones de cada recurso ───────────────────────────────────── */

const SEVERITY_BADGE: Record<string, string> = {
  critico: "bg-red-500/15 text-red-400",
  critical: "bg-red-500/15 text-red-400",
  alto: "bg-orange-500/15 text-orange-400",
  high: "bg-orange-500/15 text-orange-400",
  medio: "bg-yellow-500/15 text-yellow-400",
  medium: "bg-yellow-500/15 text-yellow-400",
  bajo: "bg-blue-500/15 text-blue-400",
  low: "bg-blue-500/15 text-blue-400",
}

function Badge({ value }: { value: unknown }) {
  const v = String(value ?? "-")
  return (
    <span className={`px-2 py-0.5 rounded text-[11px] ${SEVERITY_BADGE[v.toLowerCase()] ?? "bg-bg-primary text-text-secondary"}`}>
      {v}
    </span>
  )
}

export const routeImpactsConfig: ResourceConfig = {
  key: "route-impacts",
  title: "Impactos de Ruta",
  singular: "impacto de ruta",
  icon: "route",
  service: routeImpactsService,
  fields: [
    { key: "route_name", label: "Nombre de la vía", type: "text", required: true },
    {
      key: "route_type",
      label: "Tipo",
      type: "select",
      options: ["carretera", "avenida", "calle", "puente", "tunel", "via_ferroviaria"],
      required: true,
    },
    {
      key: "impact_level",
      label: "Nivel de impacto",
      type: "select",
      options: ["bajo", "medio", "alto", "critico"],
      required: true,
    },
    { key: "incident_id", label: "ID de incidente", type: "text", hint: "UUID del incidente (opcional)" },
    { key: "description", label: "Descripción", type: "textarea" },
    { key: "affected_from", label: "Afectado desde", type: "text", hint: "Ej: 2026-10-02 08:00" },
    { key: "affected_to", label: "Afectado hasta", type: "text" },
    { key: "alternative_route", label: "Ruta alternativa", type: "text" },
  ],
  columns: [
    { key: "route_name", label: "Vía" },
    { key: "route_type", label: "Tipo" },
    { key: "impact_level", label: "Impacto", render: (r) => <Badge value={r.impact_level} /> },
    { key: "description", label: "Descripción" },
    { key: "alternative_route", label: "Alternativa" },
  ],
  defaults: { route_type: "carretera", impact_level: "bajo" },
}

export const alertsConfig: ResourceConfig = {
  key: "alerts",
  title: "Alertas",
  singular: "alerta",
  icon: "alert",
  service: alertsService,
  fields: [
    { key: "message", label: "Mensaje", type: "textarea", required: true },
    {
      key: "severity",
      label: "Severidad",
      type: "select",
      options: ["bajo", "medio", "alto", "critico"],
      required: true,
    },
    { key: "risk_score", label: "Puntaje de riesgo", type: "number", step: "0.01" },
    {
      key: "status",
      label: "Estado",
      type: "select",
      options: ["active", "acknowledged", "resolved", "dismissed"],
    },
    { key: "event_id", label: "ID de evento", type: "number" },
  ],
  columns: [
    { key: "severity", label: "Severidad", render: (r) => <Badge value={r.severity} /> },
    { key: "message", label: "Mensaje" },
    { key: "risk_score", label: "Riesgo" },
    { key: "status", label: "Estado" },
    { key: "event_id", label: "Evento" },
  ],
  defaults: { severity: "medio", risk_score: 0, status: "active" },
}

export const correlationGroupsConfig: ResourceConfig = {
  key: "correlation-groups",
  title: "Grupos de Correlación",
  singular: "grupo de correlación",
  icon: "link",
  service: correlationGroupsService,
  fields: [
    { key: "correlation_score", label: "Puntaje de correlación", type: "number", step: "0.01", required: true },
    { key: "primary_type", label: "Tipo principal", type: "text" },
    { key: "primary_location", label: "Ubicación principal", type: "text" },
    { key: "source_count", label: "Número de fuentes", type: "number" },
    { key: "time_span_minutes", label: "Ventana temporal (min)", type: "number", step: "1" },
    { key: "incident_ids", label: "IDs de incidentes", type: "list", hint: "Separados por coma" },
    { key: "event_ids", label: "IDs de eventos", type: "list", hint: "Separados por coma" },
    { key: "narrative_keywords", label: "Palabras clave", type: "list", hint: "Separadas por coma" },
    { key: "is_consolidated", label: "Consolidado", type: "bool" },
  ],
  columns: [
    { key: "correlation_score", label: "Score" },
    { key: "primary_type", label: "Tipo" },
    { key: "primary_location", label: "Ubicación" },
    { key: "source_count", label: "Fuentes" },
    {
      key: "incident_ids",
      label: "Incidentes",
      render: (r) => String((r.incident_ids as string[] | undefined)?.length ?? 0),
    },
    { key: "is_consolidated", label: "Consolidado", render: (r) => (r.is_consolidated ? "Sí" : "No") },
  ],
  defaults: { correlation_score: 0, source_count: 0, is_consolidated: false },
}

export const recommendationsConfig: ResourceConfig = {
  key: "recommendations",
  title: "Recomendaciones",
  singular: "recomendación",
  icon: "list",
  service: recommendationsService,
  fields: [
    { key: "incident_id", label: "ID de incidente", type: "text", required: true, hint: "UUID del incidente" },
    { key: "title", label: "Título", type: "text", required: true },
    {
      key: "trigger_type",
      label: "Tipo de disparador",
      type: "select",
      options: ["patron", "umbral", "correlacion", "manual", "automatico"],
      required: true,
    },
    {
      key: "priority",
      label: "Prioridad",
      type: "select",
      options: ["baja", "media", "alta", "critica"],
      required: true,
    },
    { key: "description", label: "Descripción", type: "textarea" },
    { key: "is_applied", label: "Aplicada", type: "bool" },
    { key: "applied_by", label: "Aplicada por", type: "text" },
  ],
  columns: [
    { key: "title", label: "Título" },
    { key: "trigger_type", label: "Disparador" },
    { key: "priority", label: "Prioridad", render: (r) => <Badge value={r.priority} /> },
    { key: "is_applied", label: "Aplicada", render: (r) => (r.is_applied ? "Sí" : "No") },
    { key: "applied_by", label: "Por" },
  ],
  defaults: { trigger_type: "manual", priority: "media", is_applied: false },
}
