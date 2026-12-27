import { useState } from "react"
import type React from "react"
import { c2Service } from "../../services/c2.service"
import { useCopStore } from "../../store/useCopStore"
import { INCIDENT_TYPE_ICONS, type Severity } from "../../types/cop"

/** Tipos de incidente de uso general del COP, más los que usan los ejercicios del módulo de estudio. */
const TIPOS_COP = Object.keys(INCIDENT_TYPE_ICONS).filter((t) => t !== "default")
const TIPOS_ADICIONALES = [
  "deslizamiento", "corte_energia", "via_cerrada", "puente_cerrado", "evacuacion",
  "accidente_vehicular", "incendio_forestal",
]
const TIPOS_INCIDENTE = Array.from(new Set([...TIPOS_COP, ...TIPOS_ADICIONALES])).sort()

const SEVERIDADES: [Severity, string][] = [
  ["critico", "Crítico"], ["alto", "Alto"], ["medio", "Medio"], ["bajo", "Bajo"], ["informativo", "Informativo"],
]

const VACIO = { tipo: TIPOS_INCIDENTE[0], severidad: "medio" as Severity, titulo: "", region: "", ubicacion: "", descripcion: "", lat: "", lng: "" }

function numeroOpcional(texto: string): number | null {
  const t = texto.trim()
  if (t === "") return null
  const n = Number(t)
  return Number.isFinite(n) ? n : null
}

/** Alta manual de un incidente en el COP. Usa el mismo endpoint que el resto del COP (POST /c2/incidents). */
export function CreateIncidentModal({ onClose, onCreated }: {
  onClose: () => void
  onCreated?: (id: string) => void
}) {
  const fetchIncidents = useCopStore((s) => s.fetchIncidents)
  const [form, setForm] = useState(VACIO)
  const [enviando, setEnviando] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const crear = async (e: React.FormEvent) => {
    e.preventDefault()
    setEnviando(true)
    setError(null)
    try {
      const creado = await c2Service.createIncident({
        incident_type: form.tipo,
        title: form.titulo.trim(),
        severity: form.severidad,
        region: form.region.trim() || null,
        location_text: form.ubicacion.trim() || null,
        description: form.descripcion.trim() || null,
        lat: numeroOpcional(form.lat),
        lng: numeroOpcional(form.lng),
      })
      await fetchIncidents()
      onCreated?.(creado.id)
      onClose()
    } catch {
      setError("No se pudo crear el incidente. Revisa los datos e inténtalo de nuevo.")
    } finally {
      setEnviando(false)
    }
  }

  const campo = "bg-card-primary border border-border rounded px-2 py-1 text-xs text-text-primary"

  return (
    <div className="fixed inset-0 z-[10000] flex items-center justify-center bg-black/50">
      <div role="dialog" aria-label="Nuevo incidente" className="bg-bg-primary border border-border rounded-2xl w-full max-w-lg mx-4 max-h-[85vh] flex flex-col shadow-2xl">
        <div className="flex items-center justify-between p-4 border-b border-border">
          <h2 className="text-sm font-bold text-text-primary uppercase tracking-wider">Nuevo incidente</h2>
          <button onClick={onClose} className="text-text-secondary hover:text-text-primary" aria-label="Cerrar">✕</button>
        </div>
        <form onSubmit={crear} className="p-4 grid grid-cols-2 gap-3 text-xs overflow-y-auto">
          <label className="flex flex-col gap-1">
            <span className="text-text-secondary">Tipo</span>
            <select aria-label="Tipo de incidente" value={form.tipo} onChange={(e) => setForm({ ...form, tipo: e.target.value })} className={campo}>
              {TIPOS_INCIDENTE.map((t) => <option key={t} value={t}>{t}</option>)}
            </select>
          </label>
          <label className="flex flex-col gap-1">
            <span className="text-text-secondary">Severidad</span>
            <select aria-label="Severidad del incidente" value={form.severidad} onChange={(e) => setForm({ ...form, severidad: e.target.value as Severity })} className={campo}>
              {SEVERIDADES.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
            </select>
          </label>
          <label className="flex flex-col gap-1 col-span-2">
            <span className="text-text-secondary">Título</span>
            <input aria-label="Título del incidente" value={form.titulo} onChange={(e) => setForm({ ...form, titulo: e.target.value })} className={campo} />
          </label>
          <label className="flex flex-col gap-1">
            <span className="text-text-secondary">Región</span>
            <input aria-label="Región del incidente" value={form.region} onChange={(e) => setForm({ ...form, region: e.target.value })} className={campo} />
          </label>
          <label className="flex flex-col gap-1">
            <span className="text-text-secondary">Ubicación (texto)</span>
            <input aria-label="Ubicación del incidente" value={form.ubicacion} onChange={(e) => setForm({ ...form, ubicacion: e.target.value })} className={campo} />
          </label>
          <label className="flex flex-col gap-1">
            <span className="text-text-secondary">Latitud (opcional)</span>
            <input aria-label="Latitud del incidente" inputMode="decimal" value={form.lat} onChange={(e) => setForm({ ...form, lat: e.target.value })} className={campo} />
          </label>
          <label className="flex flex-col gap-1">
            <span className="text-text-secondary">Longitud (opcional)</span>
            <input aria-label="Longitud del incidente" inputMode="decimal" value={form.lng} onChange={(e) => setForm({ ...form, lng: e.target.value })} className={campo} />
          </label>
          <label className="flex flex-col gap-1 col-span-2">
            <span className="text-text-secondary">Descripción (opcional)</span>
            <textarea aria-label="Descripción del incidente" rows={3} value={form.descripcion} onChange={(e) => setForm({ ...form, descripcion: e.target.value })} className={campo} />
          </label>
          {error && <div role="alert" className="col-span-2 text-red-400">{error}</div>}
          <div className="col-span-2 flex justify-end gap-2">
            <button type="button" onClick={onClose} className="px-3 py-1.5 rounded border border-border text-text-secondary">Cancelar</button>
            <button type="submit" disabled={enviando || form.titulo.trim() === ""}
              className="px-3 py-1.5 rounded bg-blue-600 text-white disabled:opacity-50">
              {enviando ? "Creando…" : "Crear incidente"}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
