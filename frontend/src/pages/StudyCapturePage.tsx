import { useState } from "react"
import type React from "react"
import { useLoad } from "../hooks/useLoad"
import { useAuthStore } from "../store/useAuthStore"
import { studyService } from "../services/study.service"
import type { StudyParticipant, StudySessionView, StudyTemplateSummary } from "../services/study.service"
import { construirPayload, formularioDesdeSesion, formularioVacio, validarFicha } from "../services/studyCapture"
import type { FichaForm, Respuesta } from "../services/studyCapture"

const NO_TEMPLATES: StudyTemplateSummary[] = []
const NO_PARTICIPANTS: StudyParticipant[] = []

function mensajeError(err: unknown, respaldo: string): string {
  if (err && typeof err === "object" && "detail" in err) {
    const detalle = (err as { detail: unknown }).detail
    if (typeof detalle === "string" && detalle) return detalle
  }
  return respaldo
}

function SelectRespuesta({ value, onChange, label }: {
  value: Respuesta
  onChange: (v: Respuesta) => void
  label: string
}) {
  return (
    <select
      aria-label={label}
      value={value}
      onChange={(e) => onChange(e.target.value as Respuesta)}
      className="bg-card-primary border border-border-primary rounded px-2 py-1 text-sm"
    >
      <option value="">—</option>
      <option value="si">Sí</option>
      <option value="no">No</option>
    </select>
  )
}

export function StudyCapturePage() {
  const isAdmin = useAuthStore((s) => s.user?.role === "admin")

  const { data: status, loading: cargandoEstado } = useLoad(() => studyService.status(), [])
  const { data: plantillas } = useLoad(() => studyService.templates(), [isAdmin], isAdmin)
  const { data: participantes } = useLoad(() => studyService.participants(), [isAdmin], isAdmin)

  const [apertura, setApertura] = useState({ template_id: "", participante: "", oficial: "", demo: false })
  const [sesion, setSesion] = useState<StudySessionView | null>(null)
  const [ficha, setFicha] = useState<FichaForm | null>(null)
  const [errores, setErrores] = useState<string[]>([])
  const [error, setError] = useState<string | null>(null)
  const [aviso, setAviso] = useState<string | null>(null)
  const [ocupado, setOcupado] = useState(false)

  if (cargandoEstado) {
    return <p className="p-6 text-text-secondary">Cargando…</p>
  }
  if (!status?.enabled) {
    return (
      <section className="p-6">
        <h1 className="text-xl font-semibold mb-2">Captura de fichas</h1>
        <p className="text-text-secondary">El módulo de estudio está desactivado en este servidor.</p>
      </section>
    )
  }
  if (!isAdmin) {
    return (
      <section className="p-6">
        <h1 className="text-xl font-semibold mb-2">Captura de fichas</h1>
        <p className="text-text-secondary">Solo el observador (administrador) captura las fichas del pretest.</p>
      </section>
    )
  }

  const operadores = (participantes ?? NO_PARTICIPANTS).filter((p) => p.perfil === "operador" && p.activo)
  const oficiales = (participantes ?? NO_PARTICIPANTS).filter((p) => p.perfil === "oficial" && p.activo)
  const listaPlantillas = plantillas ?? NO_TEMPLATES

  const abrir = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    setAviso(null)
    setOcupado(true)
    try {
      const nueva = await studyService.createSession({
        template_id: Number(apertura.template_id),
        fase: "pretest",
        participante_codigo: apertura.participante,
        oficial_codigo: apertura.oficial || undefined,
        modo_captura: "manual",
        demo: apertura.demo,
      })
      setSesion(nueva)
      setFicha(formularioVacio(nueva))
      setErrores([])
    } catch (err) {
      setError(mensajeError(err, "No se pudo abrir la sesión."))
    } finally {
      setOcupado(false)
    }
  }

  const guardar = async () => {
    if (!sesion || !ficha) return
    const pendientes = validarFicha(ficha)
    setErrores(pendientes)
    setError(null)
    setAviso(null)
    if (pendientes.length > 0) return
    setOcupado(true)
    try {
      const guardada = await studyService.loadManual(sesion.id, construirPayload(ficha))
      setSesion(guardada)
      // Se vuelve a leer lo que quedó en el servidor, para que los campos muestren los datos guardados.
      setFicha(formularioDesdeSesion(guardada))
      setAviso("Fichas guardadas. Cierre la sesión cuando estén completas.")
    } catch (err) {
      setError(mensajeError(err, "No se pudieron guardar las fichas."))
    } finally {
      setOcupado(false)
    }
  }

  const cerrar = async () => {
    if (!sesion) return
    setError(null)
    setAviso(null)
    setOcupado(true)
    try {
      const cerrada = await studyService.close(sesion.id)
      setSesion(cerrada)
      setAviso("Sesión cerrada.")
    } catch (err) {
      setError(mensajeError(err, "No se pudo cerrar la sesión."))
    } finally {
      setOcupado(false)
    }
  }

  const nueva = () => {
    setSesion(null)
    setFicha(null)
    setErrores([])
    setError(null)
    setAviso(null)
  }

  const editable = sesion !== null && (sesion.estado === "preparada" || sesion.estado === "en_curso")

  return (
    <section className="p-6 space-y-6">
      <header>
        <h1 className="text-xl font-semibold">Captura de fichas (pretest)</h1>
        <p className="text-sm text-text-secondary">
          Transcriba las fichas F-01, F-02 y F-03 del papel. Los datos son ficticios; las sesiones de demostración se marcan como tales.
        </p>
      </header>

      {error && <div role="alert" className="text-sm text-red-400">{error}</div>}
      {aviso && <div role="status" className="text-sm text-green-400">{aviso}</div>}

      {!sesion && (
        <form onSubmit={abrir} className="grid gap-3 max-w-xl" aria-label="Abrir sesión de pretest">
          <label className="grid gap-1 text-sm">
            Ejercicio
            <select required value={apertura.template_id}
              onChange={(e) => setApertura({ ...apertura, template_id: e.target.value })}
              className="bg-card-primary border border-border-primary rounded px-2 py-1">
              <option value="">Seleccione un ejercicio</option>
              {listaPlantillas.map((t) => (
                <option key={t.id} value={t.id}>{`${t.codigo} v${t.version} · ${t.estado} · ${t.titulo}`}</option>
              ))}
            </select>
          </label>
          <label className="grid gap-1 text-sm">
            Participante (operador)
            <select required value={apertura.participante}
              onChange={(e) => setApertura({ ...apertura, participante: e.target.value })}
              className="bg-card-primary border border-border-primary rounded px-2 py-1">
              <option value="">Seleccione</option>
              {operadores.map((p) => <option key={p.codigo} value={p.codigo}>{p.codigo}</option>)}
            </select>
          </label>
          <label className="grid gap-1 text-sm">
            Oficial que confirma F-03 (opcional)
            <select value={apertura.oficial}
              onChange={(e) => setApertura({ ...apertura, oficial: e.target.value })}
              className="bg-card-primary border border-border-primary rounded px-2 py-1">
              <option value="">Ninguno</option>
              {oficiales.map((p) => <option key={p.codigo} value={p.codigo}>{p.codigo}</option>)}
            </select>
          </label>
          <label className="flex items-center gap-2 text-sm">
            <input type="checkbox" checked={apertura.demo}
              onChange={(e) => setApertura({ ...apertura, demo: e.target.checked })} />
            Sesión de demostración (no cuenta para la tesis)
          </label>
          <button type="submit" disabled={ocupado || !apertura.template_id || !apertura.participante}
            className="justify-self-start px-3 py-1.5 rounded bg-purple-600 text-white text-sm disabled:opacity-50">
            Abrir sesión
          </button>
        </form>
      )}

      {sesion && (
        <div className="space-y-4">
          <div className="text-sm text-text-secondary flex flex-wrap gap-4">
            <span>Región: <strong className="text-text-primary">{sesion.region}</strong></span>
            <span>Participante: <strong className="text-text-primary">{sesion.participante_codigo}</strong></span>
            <span>Ejercicio: <strong className="text-text-primary">{sesion.codigo} v{sesion.version}</strong></span>
            <span>Estado: <strong className="text-text-primary">{sesion.estado}</strong></span>
            {sesion.demo && <span className="text-amber-400">DEMO</span>}
            <button type="button" onClick={nueva} className="underline">Nueva sesión</button>
          </div>

          {editable && ficha && (
            <>
              {errores.length > 0 && (
                <ul role="alert" className="text-sm text-red-400 list-disc pl-5">
                  {errores.map((m) => <li key={m}>{m}</li>)}
                </ul>
              )}

              <h2 className="font-medium">F-01 · Tareas</h2>
              <table className="text-sm w-full">
                <thead><tr className="text-left"><th>Orden</th><th>Tarea</th><th>Inicio</th><th>Fin</th><th>Correcta</th></tr></thead>
                <tbody>
                  {ficha.tareas.map((t, idx) => (
                    <tr key={t.orden}>
                      <td>{t.orden}</td>
                      <td>{t.etiqueta}</td>
                      <td><input type="datetime-local" step="1" aria-label={`Inicio tarea ${t.orden}`} value={t.inicio}
                        onChange={(e) => setFicha(updateTarea(ficha, idx, { inicio: e.target.value }))}
                        className="bg-card-primary border border-border-primary rounded px-1 py-0.5" /></td>
                      <td><input type="datetime-local" step="1" aria-label={`Fin tarea ${t.orden}`} value={t.fin}
                        onChange={(e) => setFicha(updateTarea(ficha, idx, { fin: e.target.value }))}
                        className="bg-card-primary border border-border-primary rounded px-1 py-0.5" /></td>
                      <td><SelectRespuesta label={`Correcta tarea ${t.orden}`} value={t.correcta}
                        onChange={(v) => setFicha(updateTarea(ficha, idx, { correcta: v }))} /></td>
                    </tr>
                  ))}
                </tbody>
              </table>

              <h2 className="font-medium">F-02 · Registros integrados</h2>
              <table className="text-sm w-full">
                <thead><tr className="text-left"><th>Clave</th><th>Registro</th><th>Integrado</th></tr></thead>
                <tbody>
                  {ficha.registros.map((r, idx) => (
                    <tr key={r.clave}>
                      <td>{r.clave}</td>
                      <td>{r.etiqueta}</td>
                      <td><SelectRespuesta label={`Integrado ${r.clave}`} value={r.integrado}
                        onChange={(v) => setFicha(updateRegistro(ficha, idx, v))} /></td>
                    </tr>
                  ))}
                </tbody>
              </table>

              <h2 className="font-medium">F-03 · Información disponible (minutos desde el inicio)</h2>
              <table className="text-sm w-full">
                <thead><tr className="text-left"><th>Clave</th><th>Información</th><th>Plazo (min)</th><th>Minuto</th><th>No disponible</th></tr></thead>
                <tbody>
                  {ficha.informaciones.map((i, idx) => (
                    <tr key={i.clave}>
                      <td>{i.clave}</td>
                      <td>{i.etiqueta}</td>
                      <td>{i.plazoMin}</td>
                      <td><input type="number" min="0" step="0.01" aria-label={`Minuto ${i.clave}`} value={i.minuto}
                        disabled={i.noDisponible}
                        onChange={(e) => setFicha(updateInformacion(ficha, idx, { minuto: e.target.value }))}
                        className="bg-card-primary border border-border-primary rounded px-1 py-0.5 w-24" /></td>
                      <td><input type="checkbox" aria-label={`No disponible ${i.clave}`} checked={i.noDisponible}
                        onChange={(e) => setFicha(updateInformacion(ficha, idx, { noDisponible: e.target.checked }))} /></td>
                    </tr>
                  ))}
                </tbody>
              </table>

              <div className="flex gap-3">
                <button type="button" onClick={guardar} disabled={ocupado}
                  className="px-3 py-1.5 rounded bg-purple-600 text-white text-sm disabled:opacity-50">
                  Guardar fichas
                </button>
                <button type="button" onClick={cerrar} disabled={ocupado}
                  className="px-3 py-1.5 rounded border border-border-primary text-sm disabled:opacity-50">
                  Cerrar sesión
                </button>
              </div>
            </>
          )}

          {!editable && (sesion.tareas ?? []).length > 0 && <FichasSoloLectura sesion={sesion} />}
        </div>
      )}
    </section>
  )
}

/** Fichas ya cerradas o anuladas: se muestran tal como quedaron guardadas, sin edición. */
function FichasSoloLectura({ sesion }: { sesion: StudySessionView }) {
  const si = (v: boolean | null) => (v === null ? "—" : v ? "Sí" : "No")
  const hora = (v: string | null) => (v ? v.replace("T", " ").slice(0, 19) : "—")
  return (
    <div className="space-y-4 text-sm" aria-label="Fichas guardadas">
      <h2 className="font-medium">F-01 · Tareas</h2>
      <table className="w-full">
        <thead><tr className="text-left"><th>Orden</th><th>Tarea</th><th>Inicio</th><th>Fin</th><th>Duración (s)</th><th>Correcta</th></tr></thead>
        <tbody>
          {(sesion.tareas ?? []).map((t) => (
            <tr key={t.orden}>
              <td>{t.orden}</td><td>{t.tipo} ({t.perfil})</td><td>{hora(t.inicio)}</td><td>{hora(t.fin)}</td>
              <td>{t.duracion_seg ?? "—"}</td><td>{si(t.correcta_final)}</td>
            </tr>
          ))}
        </tbody>
      </table>

      <h2 className="font-medium">F-02 · Registros integrados</h2>
      <table className="w-full">
        <thead><tr className="text-left"><th>Clave</th><th>Registro</th><th>Integrado</th></tr></thead>
        <tbody>
          {(sesion.registros ?? []).map((r) => (
            <tr key={r.clave}><td>{r.clave}</td><td>{r.descripcion}</td><td>{si(r.integrado_final)}</td></tr>
          ))}
        </tbody>
      </table>

      <h2 className="font-medium">F-03 · Información disponible</h2>
      <table className="w-full">
        <thead><tr className="text-left"><th>Clave</th><th>Información</th><th>Plazo (min)</th><th>Minuto</th><th>A tiempo</th></tr></thead>
        <tbody>
          {(sesion.infos ?? []).map((i) => (
            <tr key={i.clave}>
              <td>{i.clave}</td><td>{i.descripcion}</td><td>{i.plazo_min}</td>
              <td>{i.minuto_disponible ?? "No disponible"}</td><td>{si(i.a_tiempo)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

function updateTarea(f: FichaForm, idx: number, cambios: Partial<FichaForm["tareas"][number]>): FichaForm {
  return { ...f, tareas: f.tareas.map((t, i) => (i === idx ? { ...t, ...cambios } : t)) }
}

function updateRegistro(f: FichaForm, idx: number, integrado: Respuesta): FichaForm {
  return { ...f, registros: f.registros.map((r, i) => (i === idx ? { ...r, integrado } : r)) }
}

function updateInformacion(f: FichaForm, idx: number, cambios: Partial<FichaForm["informaciones"][number]>): FichaForm {
  return { ...f, informaciones: f.informaciones.map((x, i) => (i === idx ? { ...x, ...cambios } : x)) }
}
