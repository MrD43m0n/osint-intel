import { useEffect, useState } from "react"
import type React from "react"
import { useLoad } from "../hooks/useLoad"
import { useAuthStore } from "../store/useAuthStore"
import { studyService } from "../services/study.service"
import type {
  StudyParticipant, StudySessionRecordView, StudySessionTaskView, StudySessionView, StudyTemplateSummary,
} from "../services/study.service"
import {
  aMs, artefactosDesdeTexto, ayudaArtefactos, desfaseServidorMs, etiquetaEvaluacion, formatoHMS, formatoMS,
  segundosDesde, segundosHastaPlazo, textoPlazo,
} from "../services/studyExecution"

const NO_SESIONES: StudySessionView[] = []
const NO_PLANTILLAS: StudyTemplateSummary[] = []
const NO_PARTICIPANTES: StudyParticipant[] = []

function mensajeError(err: unknown, respaldo: string): string {
  if (err && typeof err === "object" && "detail" in err) {
    const detalle = (err as { detail: unknown }).detail
    if (typeof detalle === "string" && detalle) return detalle
  }
  return respaldo
}

function iconoTarea(estado: string, correcta: boolean | null): string {
  if (estado === "en_curso") return "⏱"
  if (estado === "incompleta") return "⚠"
  if (estado === "completada") return correcta === false ? "❌" : correcta === true ? "✅" : "✔"
  return "⬜"
}

export function StudyExecutionPage() {
  const user = useAuthStore((s) => s.user)
  const esAdmin = user?.role === "admin"
  const puedeEjecutar = esAdmin || user?.role === "analyst"

  const { data: status, loading: cargandoEstado } = useLoad(() => studyService.status(), [])
  const { data: sesiones, reload: recargarSesiones } = useLoad(
    () => studyService.listSessions("postest"), [puedeEjecutar], puedeEjecutar,
  )
  const { data: plantillas } = useLoad(() => studyService.templates(), [esAdmin], esAdmin)
  const { data: participantes } = useLoad(() => studyService.participants(), [esAdmin], esAdmin)

  const [activa, setActiva] = useState<StudySessionView | null>(null)
  const [desfase, setDesfase] = useState(0)
  // Reloj de pantalla en ms, actualizado cada segundo. Los tiempos mostrados suman el desfase con el servidor.
  const [relojMs, setRelojMs] = useState(() => Date.now())
  const [resumen, setResumen] = useState<{ cerrados: number; total: number; tareas: number } | null>(null)
  const [finTarea, setFinTarea] = useState({ incompleta: false, motivo: "", artefactos: "" })
  const [nueva, setNueva] = useState({ template_id: "", participante: "", oficial: "", demo: false })
  const [error, setError] = useState<string | null>(null)
  const [ocupado, setOcupado] = useState(false)

  useEffect(() => {
    const id = setInterval(() => setRelojMs(Date.now()), 1000)
    return () => clearInterval(id)
  }, [])

  const ahoraMs = relojMs + desfase

  const aplicar = (s: StudySessionView) => {
    setActiva(s)
    // El reloj de pantalla tiene como mucho un segundo de atraso; cada respuesta vuelve a calcular el desfase.
    if (s.ahora) setDesfase(desfaseServidorMs(s.ahora, relojMs))
    if (s.estado === "en_curso" || s.estado === "cerrada") {
      studyService.participantSummary(s.participante_codigo, "postest")
        .then((r) => setResumen({ cerrados: r.ejercicios_cerrados, total: r.ejercicios_total, tareas: r.tareas_finalizadas }))
        .catch(() => setResumen(null))
    }
  }

  /** Ejecuta una acción contra el servidor. Devuelve true si el servidor la aceptó. */
  const ejecutar = async (accion: () => Promise<StudySessionView>, respaldo: string): Promise<boolean> => {
    setError(null)
    setOcupado(true)
    try {
      aplicar(await accion())
      return true
    } catch (err) {
      setError(mensajeError(err, respaldo))
      return false
    } finally {
      setOcupado(false)
    }
  }

  if (cargandoEstado) return <p className="p-6 text-text-secondary">Cargando…</p>
  if (!status?.enabled) {
    return (
      <section className="p-6">
        <h1 className="text-xl font-semibold mb-2">Ejecutar ejercicio</h1>
        <p className="text-text-secondary">El módulo de estudio está desactivado en este servidor.</p>
      </section>
    )
  }
  if (!puedeEjecutar) {
    return (
      <section className="p-6">
        <h1 className="text-xl font-semibold mb-2">Ejecutar ejercicio</h1>
        <p className="text-text-secondary">Solo el personal de análisis y el observador ejecutan ejercicios.</p>
      </section>
    )
  }

  const listaSesiones = sesiones ?? NO_SESIONES
  const listaPlantillas = (plantillas ?? NO_PLANTILLAS).filter((t) => t.estado === "congelado")
  const operadores = (participantes ?? NO_PARTICIPANTES).filter((p) => p.perfil === "operador" && p.activo)
  const oficiales = (participantes ?? NO_PARTICIPANTES).filter((p) => p.perfil === "oficial" && p.activo)

  const crear = async (e: React.FormEvent) => {
    e.preventDefault()
    await ejecutar(
      () => studyService.createSession({
        template_id: Number(nueva.template_id),
        fase: "postest",
        participante_codigo: nueva.participante,
        oficial_codigo: nueva.oficial || undefined,
        modo_captura: "sistema",
        demo: nueva.demo,
      }),
      "No se pudo crear el ejercicio.",
    )
  }

  const abrir = async (id: number) => {
    setError(null)
    try {
      aplicar(await studyService.getSession(id))
    } catch (err) {
      setError(mensajeError(err, "No se pudo abrir el ejercicio."))
    }
  }

  const volver = () => {
    setActiva(null)
    setResumen(null)
    setError(null)
    recargarSesiones()
  }

  if (!activa) {
    return (
      <section className="p-6 space-y-6">
        <header>
          <h1 className="text-xl font-semibold">Ejecutar ejercicio (postest)</h1>
          <p className="text-sm text-text-secondary">El cronómetro y las marcas se guardan en el servidor.</p>
        </header>
        {error && <div role="alert" className="text-sm text-red-400">{error}</div>}

        <div>
          <h2 className="font-medium mb-2">Ejercicios del postest</h2>
          {listaSesiones.length === 0 && <p className="text-sm text-text-secondary">No hay ejercicios todavía.</p>}
          <ul className="space-y-1 text-sm">
            {listaSesiones.map((s) => (
              <li key={s.id} className="flex gap-3 items-center">
                <button type="button" onClick={() => abrir(s.id)} className="underline">Abrir</button>
                <span>{s.region}</span>
                <span>{s.participante_codigo}</span>
                <span>{s.codigo} v{s.version}</span>
                <span className="text-text-secondary">{s.estado}</span>
                {s.demo && <span className="text-amber-400">DEMO</span>}
              </li>
            ))}
          </ul>
        </div>

        {esAdmin && (
          <form onSubmit={crear} className="grid gap-3 max-w-xl" aria-label="Nuevo ejercicio de postest">
            <h2 className="font-medium">Nuevo ejercicio</h2>
            <label className="grid gap-1 text-sm">
              Ejercicio congelado
              <select required value={nueva.template_id} onChange={(e) => setNueva({ ...nueva, template_id: e.target.value })}
                className="bg-card-primary border border-border-primary rounded px-2 py-1">
                <option value="">Seleccione</option>
                {listaPlantillas.map((t) => <option key={t.id} value={t.id}>{`${t.codigo} v${t.version} · ${t.titulo}`}</option>)}
              </select>
            </label>
            <label className="grid gap-1 text-sm">
              Participante (operador)
              <select required value={nueva.participante} onChange={(e) => setNueva({ ...nueva, participante: e.target.value })}
                className="bg-card-primary border border-border-primary rounded px-2 py-1">
                <option value="">Seleccione</option>
                {operadores.map((p) => <option key={p.codigo} value={p.codigo}>{p.codigo}</option>)}
              </select>
            </label>
            <label className="grid gap-1 text-sm">
              Oficial (opcional)
              <select value={nueva.oficial} onChange={(e) => setNueva({ ...nueva, oficial: e.target.value })}
                className="bg-card-primary border border-border-primary rounded px-2 py-1">
                <option value="">Ninguno</option>
                {oficiales.map((p) => <option key={p.codigo} value={p.codigo}>{p.codigo}</option>)}
              </select>
            </label>
            <label className="flex items-center gap-2 text-sm">
              <input type="checkbox" checked={nueva.demo} onChange={(e) => setNueva({ ...nueva, demo: e.target.checked })} />
              Ejercicio de demostración (no cuenta para la tesis)
            </label>
            <button type="submit" disabled={ocupado || !nueva.template_id || !nueva.participante}
              className="justify-self-start px-3 py-1.5 rounded bg-purple-600 text-white text-sm disabled:opacity-50">
              Crear ejercicio
            </button>
          </form>
        )}
      </section>
    )
  }

  // ── Ejercicio abierto ──
  const c = activa.contadores
  const tareas = [...(activa.tareas ?? [])].sort((a, b) => a.orden - b.orden)
  const registros = activa.registros ?? []
  const infos = activa.infos ?? []
  const enCurso = c?.en_curso ?? false
  const finalizadas = (c?.completadas ?? 0) + (c?.incompletas ?? 0)
  const todasFinalizadas = c !== undefined && finalizadas === c.total_tareas
  const resueltos = (c?.completadas ?? 0) + (c?.incompletas ?? 0) + (c?.informaciones_verificadas ?? 0)
  const totalItems = (c?.total_tareas ?? 0) + infos.length + registros.length
  const duracionSesion = activa.inicio
    ? segundosDesde(activa.inicio, activa.fin ? aMs(activa.fin) : ahoraMs)
    : 0
  const cerrada = activa.estado === "cerrada" || activa.estado === "anulada"

  const iniciarTarea = (tareaId: number) =>
    ejecutar(() => studyService.startTask(activa.id, tareaId), "No se pudo iniciar la tarea.")

  const finalizarTarea = async (tareaId: number) => {
    const motivo = finTarea.motivo.trim()
    if (finTarea.incompleta && motivo.length < 5) {
      setError("Una tarea incompleta exige un motivo de al menos 5 caracteres.")
      return
    }
    const ok = await ejecutar(
      () => studyService.finishTask(activa.id, tareaId, {
        incompleta: finTarea.incompleta,
        motivo: finTarea.incompleta ? motivo : undefined,
        artefactos: artefactosDesdeTexto(finTarea.artefactos),
      }),
      "No se pudo finalizar la tarea.",
    )
    if (ok) setFinTarea({ incompleta: false, motivo: "", artefactos: "" })
  }

  const cerrar = () => ejecutar(() => studyService.close(activa.id), "No se pudo cerrar el ejercicio.")

  return (
    <section className="p-6 space-y-5">
      <header className="flex flex-wrap items-end gap-6">
        <div>
          <h1 className="text-xl font-semibold">{activa.codigo} v{activa.version} · postest</h1>
          <p className="text-sm text-text-secondary">
            Región {activa.region} · Participante {activa.participante_codigo} · Estado {activa.estado}
            {activa.demo && <span className="ml-2 text-amber-400">DEMO</span>}
          </p>
        </div>
        <div aria-label="Cronómetro de la sesión" className="font-mono text-3xl">{formatoHMS(duracionSesion)}</div>
        <button type="button" onClick={volver} className="underline text-sm">Volver a la lista</button>
      </header>

      <div className="text-sm flex flex-wrap gap-6">
        <span>
          Tarea {c?.tarea_actual ?? "—"} de {c?.total_tareas ?? 0} · Completadas: {finalizadas} ·
          Correctas: {c?.correctas ?? 0} · Incorrectas: {c?.incorrectas ?? 0}
        </span>
        {resumen && (
          <span className="text-text-secondary">
            Postest de {activa.participante_codigo}: {resumen.cerrados} de {resumen.total} ejercicios · {resumen.tareas} tareas
          </span>
        )}
      </div>

      {error && <div role="alert" className="text-sm text-red-400">{error}</div>}

      {activa.estado === "preparada" && (
        <button type="button" disabled={ocupado} onClick={() => ejecutar(() => studyService.start(activa.id), "No se pudo iniciar el ejercicio.")}
          className="px-3 py-1.5 rounded bg-purple-600 text-white text-sm disabled:opacity-50">
          Iniciar ejercicio
        </button>
      )}

      <div className="grid gap-6 lg:grid-cols-[1fr_320px]">
        <div className="space-y-3">
          <h2 className="font-medium">Tareas (F-01)</h2>
          {tareas.map((t) => (
            <div key={t.id} className="border border-border-primary rounded p-3 text-sm">
              <div className="flex flex-wrap gap-3 items-center">
                <span aria-label={`Estado tarea ${t.orden}`}>{iconoTarea(t.estado, t.correcta_final)}</span>
                <span className="font-medium">Tarea {t.orden}</span>
                <span className="text-text-secondary">{t.tipo} ({t.perfil})</span>
                {t.estado === "en_curso" && t.inicio && (
                  <span className="font-mono" aria-label={`Contador tarea ${t.orden}`}>
                    {formatoMS(segundosDesde(t.inicio, ahoraMs))}
                  </span>
                )}
                {(t.estado === "completada" || t.estado === "incompleta") && t.duracion_seg !== null && (
                  <span className="text-text-secondary">duró {formatoMS(t.duracion_seg)}</span>
                )}
                {t.estado === "pendiente" && !cerrada && (
                  <button type="button" disabled={ocupado || enCurso || activa.estado !== "en_curso"}
                    onClick={() => iniciarTarea(t.id)} className="px-2 py-0.5 rounded border border-border-primary disabled:opacity-40">
                    Iniciar tarea
                  </button>
                )}
              </div>
              <p className="text-text-secondary mt-1">{t.instruccion}</p>

              {(t.estado === "completada" || t.estado === "incompleta") && (
                <div className="text-xs text-text-secondary mt-1 space-y-1">
                  {esAdmin && <p>Evaluación automática: {etiquetaEvaluacion(t.evaluacion_auto)}</p>}
                  {t.motivo_correccion && <p>Corregida por el observador: {t.motivo_correccion}</p>}
                  {esAdmin && t.detalle_evaluacion && (
                    <details>
                      <summary className="cursor-pointer">Detalle de la evaluación</summary>
                      <pre className="whitespace-pre-wrap">{JSON.stringify(t.detalle_evaluacion, null, 2)}</pre>
                    </details>
                  )}
                  {esAdmin && (
                    <CorregirTarea
                      tarea={t}
                      ocupado={ocupado}
                      onGuardar={(correcta, motivo) => ejecutar(
                        () => studyService.overrideTarea(activa.id, t.id, { correcta_final: correcta, motivo }),
                        "No se pudo corregir la tarea.",
                      )}
                    />
                  )}
                </div>
              )}

              {t.estado === "en_curso" && (
                <div className="mt-2 flex flex-wrap gap-3 items-end">
                  <label className="flex items-center gap-1">
                    <input type="checkbox" checked={finTarea.incompleta}
                      onChange={(e) => setFinTarea({ ...finTarea, incompleta: e.target.checked })} />
                    Incompleta
                  </label>
                  {finTarea.incompleta && (
                    <input aria-label="Motivo de la tarea incompleta" value={finTarea.motivo}
                      onChange={(e) => setFinTarea({ ...finTarea, motivo: e.target.value })}
                      className="bg-card-primary border border-border-primary rounded px-2 py-1 w-64" />
                  )}
                  <input aria-label="IDs de artefactos" placeholder={ayudaArtefactos(t.tipo)} title={ayudaArtefactos(t.tipo)} value={finTarea.artefactos}
                    onChange={(e) => setFinTarea({ ...finTarea, artefactos: e.target.value })}
                    className="bg-card-primary border border-border-primary rounded px-2 py-1 w-64" />
                  <button type="button" disabled={ocupado} onClick={() => finalizarTarea(t.id)}
                    className="px-3 py-1 rounded bg-purple-600 text-white disabled:opacity-50">
                    Finalizar tarea
                  </button>
                </div>
              )}
            </div>
          ))}
        </div>

        <aside className="space-y-4 text-sm" aria-label="Lista de verificación">
          <div>
            <div className="flex justify-between mb-1">
              <span>Ítems verificados</span>
              <span>{resueltos} de {totalItems}</span>
            </div>
            <div className="h-2 bg-card-primary rounded">
              <div className="h-2 bg-purple-600 rounded" style={{ width: `${totalItems ? (resueltos / totalItems) * 100 : 0}%` }} />
            </div>
          </div>

          <div>
            <h3 className="font-medium mb-1">Información requerida (F-03)</h3>
            {infos.map((i) => {
              const resta = activa.inicio ? segundosHastaPlazo(activa.inicio, i.plazo_min, ahoraMs) : 0
              const pendiente = i.a_tiempo === null
              return (
                <div key={i.id} className="border-b border-border-primary py-2">
                  <div>{i.clave} · {i.descripcion}</div>
                  {pendiente ? (
                    <div className="flex flex-wrap gap-2 items-center mt-1">
                      <span className={resta < 0 ? "text-red-400" : ""} aria-label={`Plazo ${i.clave}`}>
                        ⏰ {textoPlazo(resta)}
                      </span>
                      {activa.estado === "en_curso" && (
                        <>
                          <button type="button" disabled={ocupado}
                            onClick={() => ejecutar(() => studyService.infoAvailable(activa.id, i.id), "No se pudo registrar.")}
                            className="px-2 py-0.5 rounded border border-border-primary">Información disponible</button>
                          <button type="button" disabled={ocupado}
                            onClick={() => ejecutar(() => studyService.infoUnavailable(activa.id, i.id), "No se pudo registrar.")}
                            className="px-2 py-0.5 rounded border border-border-primary">No disponible</button>
                        </>
                      )}
                    </div>
                  ) : (
                    <div className="text-text-secondary">
                      {i.minuto_disponible !== null ? `disponible al minuto ${i.minuto_disponible}` : "no disponible"}
                      {" · "}{i.a_tiempo ? "✅ a tiempo" : "⏰ fuera de plazo"}
                      {i.confirmado_por && ` · ${i.confirmado_por}`}
                    </div>
                  )}
                </div>
              )
            })}
          </div>

          <div>
            <h3 className="font-medium mb-1">Registros requeridos (F-02)</h3>
            {registros.map((r) => (
              <div key={r.id} className="text-text-secondary space-y-1 pb-1">
                <p>
                  {r.clave}: {r.integrado_final === null ? "se verifica al cerrar" : r.integrado_final ? "✅ integrado" : "❌ no integrado"}
                </p>
                {esAdmin && r.integrado_auto !== undefined && (
                  <p className="text-xs">Evaluación automática: {r.integrado_auto === null ? "—" : r.integrado_auto ? "integrado" : "no integrado"}</p>
                )}
                {esAdmin && r.detalle_integracion && (
                  <details className="text-xs">
                    <summary className="cursor-pointer">Detalle de la integración</summary>
                    <pre className="whitespace-pre-wrap">{JSON.stringify(r.detalle_integracion, null, 2)}</pre>
                  </details>
                )}
                {esAdmin && r.integrado_final !== null && (
                  <CorregirRegistro
                    registro={r}
                    ocupado={ocupado}
                    onGuardar={(integrado, motivo) => ejecutar(
                      () => studyService.overrideRegistro(activa.id, r.id, { integrado_final: integrado, motivo }),
                      "No se pudo corregir el registro.",
                    )}
                  />
                )}
              </div>
            ))}
          </div>

          {(activa.semillas ?? []).length > 0 && (
            <details open>
              <summary className="font-medium cursor-pointer">Fuentes del escenario</summary>
              <ul className="space-y-2 mt-2 text-xs">
                {(activa.semillas ?? []).map((x) => (
                  <li key={x.clave}>
                    <span className="font-medium">{x.clave}</span> · {x.fuente} ({x.tipo})
                    <p className="text-text-secondary">{x.contenido}</p>
                  </li>
                ))}
              </ul>
            </details>
          )}

          {!cerrada && (
            <div className="space-y-2">
              <button type="button" disabled={!esAdmin || !todasFinalizadas || activa.estado !== "en_curso" || ocupado}
                onClick={cerrar} className="w-full px-3 py-1.5 rounded bg-purple-600 text-white disabled:opacity-40">
                Cerrar ejercicio
              </button>
              {!esAdmin && <p className="text-text-secondary">Solo el observador cierra el ejercicio.</p>}
              {esAdmin && !todasFinalizadas && <p className="text-text-secondary">Finalice todas las tareas para cerrar.</p>}
            </div>
          )}
        </aside>
      </div>

      {puedeEjecutar && (
        <CrearIncidente
          tareaEnCurso={tareas.some((t) => t.estado === "en_curso")}
          onUsarId={(id) => setFinTarea((f) => ({ ...f, artefactos: f.artefactos ? `${f.artefactos}, ${id}` : id }))}
        />
      )}
    </section>
  )
}

const TIPOS_INCIDENTE = [
  "accidente_vehicular", "corte_energia", "deslizamiento", "evacuacion",
  "incendio", "incendio_forestal", "puente_cerrado", "via_cerrada",
]
const SEVERIDADES: [string, string][] = [
  ["critico", "Crítico"], ["alto", "Alto"], ["medio", "Medio"], ["bajo", "Bajo"], ["informativo", "Informativo"],
]
const REGION_ESCENARIO = "Región Simulada Norte"

/**
 * Crea un incidente del COP desde el ejercicio para que el participante lo declare como artefacto.
 * Pensado para el módulo del estudio: no cambia la pantalla COP.
 */
function CrearIncidente({ tareaEnCurso, onUsarId }: { tareaEnCurso: boolean; onUsarId: (id: string) => void }) {
  const [form, setForm] = useState({ tipo: "deslizamiento", severidad: "medio", titulo: "", region: REGION_ESCENARIO, descripcion: "" })
  const [creado, setCreado] = useState<{ id: string; titulo: string } | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [enviando, setEnviando] = useState(false)

  const crear = async (e: React.FormEvent) => {
    e.preventDefault()
    setEnviando(true)
    setError(null)
    try {
      const r = await studyService.createIncident({
        incident_type: form.tipo,
        title: form.titulo.trim(),
        severity: form.severidad,
        region: form.region.trim() || null,
        description: form.descripcion.trim() || null,
      })
      setCreado({ id: r.id, titulo: r.title })
      setForm((f) => ({ ...f, titulo: "", descripcion: "" }))
    } catch (err) {
      setError(mensajeError(err, "No se pudo crear el incidente."))
    } finally {
      setEnviando(false)
    }
  }

  return (
    <section aria-label="Crear incidente" className="border border-border-primary rounded p-3 space-y-2 text-sm">
      <h2 className="font-medium">Crear incidente del ejercicio</h2>
      <p className="text-text-secondary">
        Crea el incidente dentro de la ventana de la tarea. Luego usa su ID en «IDs de artefactos».
        {!tareaEnCurso && " Inicia primero la tarea que lo necesita."}
      </p>
      <form onSubmit={crear} className="flex flex-wrap gap-2 items-end">
        <label className="flex flex-col gap-0.5">
          <span>Tipo</span>
          <select aria-label="Tipo de incidente" value={form.tipo} onChange={(e) => setForm({ ...form, tipo: e.target.value })}
            className="bg-card-primary border border-border-primary rounded px-2 py-1">
            {TIPOS_INCIDENTE.map((t) => <option key={t} value={t}>{t}</option>)}
          </select>
        </label>
        <label className="flex flex-col gap-0.5">
          <span>Severidad</span>
          <select aria-label="Severidad del incidente" value={form.severidad} onChange={(e) => setForm({ ...form, severidad: e.target.value })}
            className="bg-card-primary border border-border-primary rounded px-2 py-1">
            {SEVERIDADES.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
          </select>
        </label>
        <label className="flex flex-col gap-0.5">
          <span>Región</span>
          <input aria-label="Región del incidente" value={form.region} onChange={(e) => setForm({ ...form, region: e.target.value })}
            className="bg-card-primary border border-border-primary rounded px-2 py-1 w-56" />
        </label>
        <label className="flex flex-col gap-0.5">
          <span>Título</span>
          <input aria-label="Título del incidente" value={form.titulo} onChange={(e) => setForm({ ...form, titulo: e.target.value })}
            className="bg-card-primary border border-border-primary rounded px-2 py-1 w-64" />
        </label>
        <label className="flex flex-col gap-0.5">
          <span>Descripción (opcional)</span>
          <input aria-label="Descripción del incidente" value={form.descripcion} onChange={(e) => setForm({ ...form, descripcion: e.target.value })}
            className="bg-card-primary border border-border-primary rounded px-2 py-1 w-64" />
        </label>
        <button type="submit" disabled={enviando || form.titulo.trim() === ""}
          className="px-3 py-1 rounded bg-purple-600 text-white disabled:opacity-50">
          Crear incidente
        </button>
      </form>
      {error && <div role="alert" className="text-red-400">{error}</div>}
      {creado && (
        <div role="status" className="flex flex-wrap gap-2 items-center">
          <span>Incidente creado: {creado.titulo}. ID: <code className="font-mono">{creado.id}</code></span>
          <button type="button" disabled={!tareaEnCurso} onClick={() => onUsarId(creado.id)}
            className="px-2 py-0.5 rounded border border-border-primary disabled:opacity-40">
            Usar ID en la tarea
          </button>
        </div>
      )}
    </section>
  )
}

/** Corrección del observador sobre la evaluación de una tarea finalizada. El motivo es obligatorio. */
function CorregirTarea({ tarea, ocupado, onGuardar }: {
  tarea: StudySessionTaskView
  ocupado: boolean
  onGuardar: (correcta: boolean, motivo: string) => void
}) {
  const [correcta, setCorrecta] = useState<"si" | "no">(tarea.correcta_final === false ? "no" : "si")
  const [motivo, setMotivo] = useState("")
  return (
    <div className="flex flex-wrap gap-2 items-center pt-1">
      <span>Corrección del observador:</span>
      <select aria-label={`Corregir tarea ${tarea.orden}`} value={correcta}
        onChange={(e) => setCorrecta(e.target.value as "si" | "no")}
        className="bg-card-primary border border-border-primary rounded px-1 py-0.5">
        <option value="si">Correcta</option>
        <option value="no">Incorrecta</option>
      </select>
      <input aria-label={`Motivo corrección tarea ${tarea.orden}`} value={motivo} placeholder="Motivo (mín. 5 caracteres)"
        onChange={(e) => setMotivo(e.target.value)}
        className="bg-card-primary border border-border-primary rounded px-1 py-0.5 w-56" />
      <button type="button" disabled={ocupado || motivo.trim().length < 5}
        onClick={() => onGuardar(correcta === "si", motivo.trim())}
        className="px-2 py-0.5 rounded border border-border-primary disabled:opacity-40">
        Guardar corrección
      </button>
    </div>
  )
}

/** Corrección del observador sobre la integración de un registro de F-02. El motivo es obligatorio. */
function CorregirRegistro({ registro, ocupado, onGuardar }: {
  registro: StudySessionRecordView
  ocupado: boolean
  onGuardar: (integrado: boolean, motivo: string) => void
}) {
  const [integrado, setIntegrado] = useState<"si" | "no">(registro.integrado_final === false ? "no" : "si")
  const [motivo, setMotivo] = useState("")
  return (
    <div className="flex flex-wrap gap-2 items-center text-xs pt-1">
      <span>Corrección:</span>
      <select aria-label={`Corregir integración ${registro.clave}`} value={integrado}
        onChange={(e) => setIntegrado(e.target.value as "si" | "no")}
        className="bg-card-primary border border-border-primary rounded px-1 py-0.5">
        <option value="si">Integrado</option>
        <option value="no">No integrado</option>
      </select>
      <input aria-label={`Motivo corrección ${registro.clave}`} value={motivo} placeholder="Motivo (mín. 5 caracteres)"
        onChange={(e) => setMotivo(e.target.value)}
        className="bg-card-primary border border-border-primary rounded px-1 py-0.5 w-48" />
      <button type="button" disabled={ocupado || motivo.trim().length < 5}
        onClick={() => onGuardar(integrado === "si", motivo.trim())}
        className="px-2 py-0.5 rounded border border-border-primary disabled:opacity-40">
        Guardar corrección
      </button>
    </div>
  )
}
