import { useState } from "react"
import { useLoad } from "../hooks/useLoad"
import { useAuthStore } from "../store/useAuthStore"
import { studyService } from "../services/study.service"
import { MODULOS, mensajeError } from "../services/studyExecution"

// Al imprimir solo sale el expediente: sin menú, sin respuestas y en negro sobre blanco.
const IMPRESION = `@media print {
  body * { visibility: hidden; }
  .expediente, .expediente * { visibility: visible; color: #000 !important; }
  .expediente { position: absolute; left: 0; top: 0; width: 100%; background: #fff; }
}`

/** Revisión de los ejercicios (solo el observador): expediente imprimible para el pretest, respuestas y congelado. */
export function StudyExercisesPage() {
  const esAdmin = useAuthStore((s) => s.user?.role === "admin")
  const { data: plantillas, reload } = useLoad(() => studyService.templates(), [esAdmin], esAdmin)
  const [id, setId] = useState("")
  const { data: detalle, reload: recargarDetalle } = useLoad(() => studyService.template(Number(id)), [id], id !== "")
  const [error, setError] = useState<string | null>(null)
  const [confirmar, setConfirmar] = useState(false)

  if (!esAdmin) return <p className="p-6 text-text-secondary">Solo el observador revisa los ejercicios del estudio.</p>

  const integradas = (plantillas ?? []).filter((t) => t.integrada)
  const d = id !== "" && detalle?.id === Number(id) ? detalle : null

  const congelar = async () => {
    setError(null)
    try {
      await studyService.freezeTemplate(Number(id))
      reload()
      recargarDetalle()
    } catch (err) {
      setError(mensajeError(err, "No se pudo congelar el ejercicio."))
    } finally {
      setConfirmar(false)
    }
  }

  return (
    <section className="p-6 space-y-6 text-sm">
      <style>{IMPRESION}</style>
      <header>
        <h1 className="text-xl font-semibold">Ejercicios del estudio</h1>
        <p className="text-text-secondary">
          Revisa cada ejercicio, imprime su expediente para el pretest y congélalo cuando esté aprobado.
        </p>
      </header>
      <label className="grid gap-1 max-w-xl">
        Ejercicio
        <select value={id} onChange={(e) => { setId(e.target.value); setConfirmar(false); setError(null) }}
          className="bg-card-primary border border-border-primary rounded px-2 py-1">
          <option value="">Seleccione</option>
          {integradas.map((t) => <option key={t.id} value={t.id}>{`${t.codigo} v${t.version} · ${t.titulo} [${t.estado}]`}</option>)}
        </select>
      </label>
      {error && <div role="alert" className="text-red-400">{error}</div>}

      {d && (
        <>
          <div className="flex flex-wrap gap-3 items-center">
            <button type="button" onClick={() => window.print()} className="px-3 py-1.5 rounded border border-border-primary">
              Imprimir expediente
            </button>
            {d.estado !== "congelado" && !confirmar && (
              <button type="button" onClick={() => setConfirmar(true)} className="px-3 py-1.5 rounded bg-purple-600 text-white">
                Congelar ejercicio
              </button>
            )}
            {confirmar && (
              <span className="flex flex-wrap gap-3 items-center">
                Un ejercicio congelado ya no se puede editar ni descongelar.
                <button type="button" onClick={congelar} className="px-3 py-1.5 rounded bg-purple-600 text-white">Sí, congelar</button>
                <button type="button" onClick={() => setConfirmar(false)} className="underline">Cancelar</button>
              </span>
            )}
            {d.estado === "congelado" && <span className="text-text-secondary">Congelado: listo para usar en la tesis.</span>}
          </div>

          <article className="expediente space-y-4 max-w-3xl border border-border-primary rounded p-4" aria-label="Expediente">
            <h2 className="text-lg font-semibold">{d.codigo} v{d.version} · {d.titulo}</h2>
            <p>{d.escenario}</p>
            <h3 className="font-medium">Información recibida</h3>
            <ul className="space-y-1">
              {d.semillas.map((s) => <li key={s.clave}><strong>{s.fuente}:</strong> {s.contenido}</li>)}
            </ul>
            <h3 className="font-medium">Tareas</h3>
            <ol className="space-y-2">
              {d.tareas.map((t) => (
                <li key={t.orden}>
                  {t.orden}. {t.instruccion}
                  {opciones(t.clave_respuesta).length > 0 && <div>Alternativas: {opciones(t.clave_respuesta).join(" · ")}</div>}
                </li>
              ))}
            </ol>
          </article>

          <section aria-label="Solo para el observador" className="space-y-3 max-w-3xl">
            <h2 className="font-medium">Solo para el observador (no se imprime)</h2>
            <ul className="space-y-2">
              {d.tareas.map((t) => (
                <li key={t.orden}>
                  Tarea {t.orden} · {MODULOS[t.modulo ?? ""]?.nombre} · {t.guia}
                  <div className="text-text-secondary">Respuesta: {textoClave(t.clave_respuesta)}</div>
                </li>
              ))}
            </ul>
            <h3 className="font-medium">Registros requeridos (F-02)</h3>
            <ul>{d.registros_requeridos.map((r) => <li key={r.clave}>{r.clave} · {r.descripcion}</li>)}</ul>
            <h3 className="font-medium">Información requerida y plazo (F-03)</h3>
            <ul>{d.informaciones_requeridas.map((i) => <li key={i.clave}>{i.clave} · {i.descripcion}: {i.plazo_min} min</li>)}</ul>
          </section>
        </>
      )}
    </section>
  )
}

function opciones(clave?: Record<string, unknown>): string[] {
  return Array.isArray(clave?.opciones) ? (clave.opciones as string[]) : []
}

function textoClave(clave: Record<string, unknown> = {}): string {
  return Object.entries(clave)
    .filter(([k]) => k !== "opciones" && !k.startsWith("_"))
    .map(([k, v]) => (k === "correcta" ? String(v) : `${k.replace(/_/g, " ")}: ${v}`))
    .join(" · ")
}
