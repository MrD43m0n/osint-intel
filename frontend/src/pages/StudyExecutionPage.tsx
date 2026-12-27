import { useCallback, useEffect, useState } from "react"
import type React from "react"
import { useLoad } from "../hooks/useLoad"
import { useAuthStore } from "../store/useAuthStore"
import { StudyParticipants } from "../components/study/StudyParticipants"
import { studyService } from "../services/study.service"
import type { StudyParticipant, StudySessionView, StudyTemplateSummary } from "../services/study.service"
import {
  MODULOS, aMs, desfaseServidorMs, etiquetaEvaluacion, formatoHMS, formatoMS, mensajeError, segundosDesde,
  segundosHastaPlazo, textoPlazo,
} from "../services/studyExecution"

const NO_SESIONES: StudySessionView[] = []
const NO_PLANTILLAS: StudyTemplateSummary[] = []
const NO_PARTICIPANTES: StudyParticipant[] = []
const SEGUIMIENTO_MS = 5_000
const CAMPO = "bg-card-primary border border-border-primary rounded px-2 py-1"

function iconoTarea(estado: string, correcta: boolean | null): string {
  if (estado === "en_curso") return "⏱"
  if (estado === "incompleta") return "⚠"
  if (estado === "completada") return correcta === false ? "❌" : correcta === true ? "✅" : "✔"
  return "⬜"
}

function Aviso({ children }: { children: React.ReactNode }) {
  return (
    <section className="p-6">
      <h1 className="text-xl font-semibold mb-2">Ejecutar ejercicio</h1>
      <p className="text-text-secondary">{children}</p>
    </section>
  )
}

/**
 * Vista del observador del postest: abre el ejercicio, sigue su avance, corrige con motivo y lo cierra.
 * El participante trabaja en los módulos con el panel flotante (StudyTaskPanel).
 */
export function StudyExecutionPage() {
  const user = useAuthStore((s) => s.user)
  const esAdmin = user?.role === "admin"

  const { data: status, loading: cargandoEstado } = useLoad(() => studyService.status(), [])
  const { data: sesiones, reload: recargarSesiones } = useLoad(() => studyService.listSessions("postest"), [esAdmin], esAdmin)
  const { data: plantillas } = useLoad(() => studyService.templates(), [esAdmin], esAdmin)
  const { data: participantes, reload: recargarParticipantes } = useLoad(() => studyService.participants(), [esAdmin], esAdmin)

  const [activa, setActiva] = useState<StudySessionView | null>(null)
  const [desfase, setDesfase] = useState(0)
  // Reloj de pantalla en ms, actualizado cada segundo. Los tiempos mostrados suman el desfase con el servidor.
  const [relojMs, setRelojMs] = useState(() => Date.now())
  const [nueva, setNueva] = useState({ template_id: "", participante: "", oficial: "", demo: false })
  const [motivoAnular, setMotivoAnular] = useState("")
  const [error, setError] = useState<string | null>(null)
  const [ocupado, setOcupado] = useState(false)

  useEffect(() => {
    const id = setInterval(() => setRelojMs(Date.now()), 1000)
    return () => clearInterval(id)
  }, [])

  const aplicar = useCallback((s: StudySessionView) => {
    setActiva(s)
    setRelojMs(Date.now())
    if (s.ahora) setDesfase(desfaseServidorMs(s.ahora, Date.now()))
  }, [])

  // Seguimiento: mientras el ejercicio está abierto se consulta su avance.
  const seguirId = activa && !ocupado && (activa.estado === "en_curso" || activa.estado === "preparada") ? activa.id : null
  useEffect(() => {
    if (seguirId === null) return
    let vigente = true
    const id = setInterval(() => {
      studyService.getSession(seguirId).then((s) => { if (vigente) aplicar(s) }).catch(() => { /* se reintenta */ })
    }, SEGUIMIENTO_MS)
    return () => {
      vigente = false
      clearInterval(id)
    }
  }, [seguirId, aplicar])

  if (cargandoEstado) return <p className="p-6 text-text-secondary">Cargando…</p>
  if (!status?.enabled) return <Aviso>El módulo de estudio está desactivado en este servidor.</Aviso>
  if (user?.role === "analyst") {
    return (
      <Aviso>
        Los ejercicios se hacen en los módulos de la plataforma. Cuando tengas uno asignado, verás un panel
        flotante abajo a la izquierda, en cualquier pantalla, con la tarea y el cronómetro.
      </Aviso>
    )
  }
  if (!esAdmin) return <Aviso>Solo el personal de análisis y el observador ejecutan ejercicios.</Aviso>

  /** Ejecuta una acción contra el servidor y muestra la sesión que devuelve. */
  const ejecutar = async (accion: () => Promise<StudySessionView>, respaldo: string) => {
    setError(null)
    setOcupado(true)
    try {
      aplicar(await accion())
    } catch (err) {
      setError(mensajeError(err, respaldo))
    } finally {
      setOcupado(false)
    }
  }

  if (!activa) {
    const listaSesiones = sesiones ?? NO_SESIONES
    const listaParticipantes = participantes ?? NO_PARTICIPANTES
    const listaPlantillas = (plantillas ?? NO_PLANTILLAS)
      .filter((t) => t.integrada && (t.estado === "congelado" || nueva.demo))
    const operadores = listaParticipantes.filter((p) => p.perfil === "operador" && p.activo)
    const oficiales = listaParticipantes.filter((p) => p.perfil === "oficial" && p.activo)

    const crear = (e: React.FormEvent) => {
      e.preventDefault()
      return ejecutar(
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

    return (
      <section className="p-6 space-y-6">
        <header>
          <h1 className="text-xl font-semibold">Ejecutar ejercicio (postest)</h1>
          <p className="text-sm text-text-secondary">
            El participante trabaja en los módulos con su usuario. El sistema registra sus acciones, tiempos y resultados.
          </p>
        </header>
        {error && <div role="alert" className="text-sm text-red-400">{error}</div>}

        <div>
          <h2 className="font-medium mb-2">Ejercicios del postest</h2>
          {listaSesiones.length === 0 && <p className="text-sm text-text-secondary">No hay ejercicios todavía.</p>}
          <ul className="space-y-1 text-sm">
            {listaSesiones.map((s) => (
              <li key={s.id} className="flex gap-3 items-center">
                <button type="button" className="underline"
                  onClick={() => ejecutar(() => studyService.getSession(s.id), "No se pudo abrir el ejercicio.")}>Abrir</button>
                <span>{s.participante_codigo}</span>
                <span>{s.codigo} v{s.version}</span>
                <span className="text-text-secondary">{s.estado}</span>
                {s.demo && <span className="text-amber-400">DEMO</span>}
              </li>
            ))}
          </ul>
        </div>

        <form onSubmit={crear} className="grid gap-3 max-w-xl text-sm" aria-label="Nuevo ejercicio de postest">
          <h2 className="font-medium text-base">Nuevo ejercicio</h2>
          <label className="flex items-center gap-2">
            <input type="checkbox" checked={nueva.demo}
              onChange={(e) => setNueva({ ...nueva, demo: e.target.checked, template_id: "" })} />
            Ejercicio de demostración (no cuenta para la tesis y admite borradores)
          </label>
          <label className="grid gap-1">
            Ejercicio
            <select required value={nueva.template_id} className={CAMPO}
              onChange={(e) => setNueva({ ...nueva, template_id: e.target.value })}>
              <option value="">Seleccione</option>
              {listaPlantillas.map((t) => (
                <option key={t.id} value={t.id}>
                  {`${t.codigo} v${t.version} · ${t.titulo}${t.estado === "congelado" ? "" : ` [${t.estado}]`}`}
                </option>
              ))}
            </select>
          </label>
          {listaPlantillas.length === 0 && (
            <p className="text-text-secondary">No hay ejercicios congelados. Revísalos y congélalos para usarlos en la tesis.</p>
          )}
          <label className="grid gap-1">
            Participante (operador)
            <select required value={nueva.participante} className={CAMPO}
              onChange={(e) => setNueva({ ...nueva, participante: e.target.value })}>
              <option value="">Seleccione</option>
              {operadores.map((p) => (
                <option key={p.codigo} value={p.codigo} disabled={!p.usuario}>
                  {p.usuario ? `${p.codigo} · ${p.usuario}` : `${p.codigo} · sin usuario vinculado`}
                </option>
              ))}
            </select>
          </label>
          <label className="grid gap-1">
            Oficial (opcional)
            <select value={nueva.oficial} className={CAMPO} onChange={(e) => setNueva({ ...nueva, oficial: e.target.value })}>
              <option value="">Ninguno</option>
              {oficiales.map((p) => <option key={p.codigo} value={p.codigo}>{p.codigo}</option>)}
            </select>
          </label>
          <button type="submit" disabled={ocupado || !nueva.template_id || !nueva.participante}
            className="justify-self-start px-3 py-1.5 rounded bg-purple-600 text-white disabled:opacity-50">
            Crear ejercicio
          </button>
        </form>

        <StudyParticipants participantes={listaParticipantes} onCambio={recargarParticipantes} />
      </section>
    )
  }

  // ── Ejercicio abierto ──
  const ahoraMs = relojMs + desfase
  const c = activa.contadores
  const tareas = [...(activa.tareas ?? [])].sort((a, b) => a.orden - b.orden)
  const registros = activa.registros ?? []
  const infos = activa.infos ?? []
  const finalizadas = (c?.completadas ?? 0) + (c?.incompletas ?? 0)
  const todasFinalizadas = c !== undefined && finalizadas === c.total_tareas
  const cerrada = activa.estado === "cerrada" || activa.estado === "anulada"
  const duracionSesion = activa.inicio ? segundosDesde(activa.inicio, activa.fin ? aMs(activa.fin) : ahoraMs) : 0

  const volver = () => {
    setActiva(null)
    setError(null)
    setMotivoAnular("")
    recargarSesiones()
  }

  return (
    <section className="p-6 space-y-5">
      <header className="flex flex-wrap items-end gap-6">
        <div>
          <h1 className="text-xl font-semibold">{activa.codigo} v{activa.version} · {activa.titulo}</h1>
          <p className="text-sm text-text-secondary">
            Participante {activa.participante_codigo} · Estado {activa.estado}
            {activa.demo && <span className="ml-2 text-amber-400">DEMO</span>}
          </p>
        </div>
        <div aria-label="Cronómetro de la sesión" className="font-mono text-3xl">{formatoHMS(duracionSesion)}</div>
        <button type="button" onClick={volver} className="underline text-sm">Volver a la lista</button>
      </header>

      <p className="text-sm">
        Terminadas: {finalizadas} de {c?.total_tareas ?? 0} · Correctas: {c?.correctas ?? 0} · Incorrectas: {c?.incorrectas ?? 0}
      </p>

      {error && <div role="alert" className="text-sm text-red-400">{error}</div>}
      {activa.captura_fallida && (
        <div role="alert" className="text-sm text-amber-400">
          Alguna acción del participante no se pudo registrar. Revisa las tareas y corrige con motivo si corresponde.
        </div>
      )}
      {activa.integrada === false && !cerrada && (
        <p className="text-sm text-amber-400">Este ejercicio es de una versión anterior y ya no se ejecuta. Anúlalo y usa la versión nueva.</p>
      )}

      {activa.estado === "preparada" && activa.integrada !== false && (
        <div className="space-y-2 text-sm">
          <p className="text-text-secondary">
            El participante puede iniciarlo desde su panel. También puedes iniciarlo tú. Al iniciar, el escenario aparece en los módulos.
          </p>
          <button type="button" disabled={ocupado} onClick={() => ejecutar(() => studyService.start(activa.id), "No se pudo iniciar el ejercicio.")}
            className="px-3 py-1.5 rounded bg-purple-600 text-white disabled:opacity-50">
            Iniciar ejercicio
          </button>
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-[1fr_360px]">
        <div className="space-y-3">
          <h2 className="font-medium">Tareas (F-01)</h2>
          {tareas.map((t) => {
            const terminada = t.estado === "completada" || t.estado === "incompleta"
            return (
              <div key={t.id} className="border border-border-primary rounded p-3 text-sm">
                <div className="flex flex-wrap gap-3 items-center">
                  <span aria-label={`Estado tarea ${t.orden}`}>{iconoTarea(t.estado, t.correcta_final)}</span>
                  <span className="font-medium">Tarea {t.orden}</span>
                  <span className="text-text-secondary">
                    {t.tipo}{t.modulo && MODULOS[t.modulo] ? ` · ${MODULOS[t.modulo].nombre}` : ""}
                  </span>
                  {t.estado === "en_curso" && t.inicio && (
                    <span className="font-mono" aria-label={`Contador tarea ${t.orden}`}>{formatoMS(segundosDesde(t.inicio, ahoraMs))}</span>
                  )}
                  {terminada && t.duracion_seg !== null && <span className="text-text-secondary">duró {formatoMS(t.duracion_seg)}</span>}
                </div>
                <p className="text-text-secondary mt-1">{t.instruccion}</p>
                {terminada && (
                  <div className="text-xs text-text-secondary mt-1 space-y-1">
                    <p>Evaluación automática: {etiquetaEvaluacion(t.evaluacion_auto)}</p>
                    {t.motivo_correccion && <p>Corregida por el observador: {t.motivo_correccion}</p>}
                    <Detalle titulo="Detalle de la evaluación" datos={t.detalle_evaluacion} />
                    <Corregir etiqueta={`tarea ${t.orden}`} si="Correcta" no="Incorrecta" actual={t.correcta_final} ocupado={ocupado}
                      onGuardar={(valor, motivo) => ejecutar(
                        () => studyService.overrideTarea(activa.id, t.id, { correcta_final: valor, motivo }), "No se pudo corregir la tarea.")} />
                  </div>
                )}
              </div>
            )
          })}
        </div>

        <aside className="space-y-4 text-sm" aria-label="Lista de verificación">
          <div>
            <h3 className="font-medium mb-1">Información requerida (F-03)</h3>
            {infos.map((i) => (
              <div key={i.id} className="border-b border-border-primary py-2 space-y-1">
                <div>{i.clave} · {i.descripcion}</div>
                {i.a_tiempo === null ? (
                  <div className="text-text-secondary" aria-label={`Plazo ${i.clave}`}>
                    {activa.estado === "en_curso" && activa.inicio
                      ? `⏰ ${textoPlazo(segundosHastaPlazo(activa.inicio, i.plazo_min, ahoraMs))} · se verifica al cerrar`
                      : `Plazo: ${i.plazo_min} min`}
                  </div>
                ) : (
                  <>
                    <div className="text-text-secondary">
                      {i.minuto_disponible !== null ? `disponible al minuto ${i.minuto_disponible.toFixed(2)}` : "no disponible"}
                      {" · "}{i.a_tiempo ? "✅ a tiempo" : "⏰ fuera de plazo"}
                    </div>
                    {i.motivo_correccion && <p className="text-xs text-text-secondary">Corregida por el observador: {i.motivo_correccion}</p>}
                    <Corregir etiqueta={i.clave} si="A tiempo" no="Fuera de plazo" actual={i.a_tiempo} ocupado={ocupado}
                      onGuardar={(valor, motivo) => ejecutar(
                        () => studyService.overrideInfo(activa.id, i.id, { a_tiempo: valor, motivo }), "No se pudo corregir la información.")} />
                  </>
                )}
              </div>
            ))}
          </div>

          <div>
            <h3 className="font-medium mb-1">Registros requeridos (F-02)</h3>
            {registros.map((r) => (
              <div key={r.id} className="border-b border-border-primary py-2 space-y-1">
                <p>{r.clave} · {r.descripcion}</p>
                <p className="text-text-secondary">
                  {r.integrado_final === null ? "se verifica al cerrar" : r.integrado_final ? "✅ integrado" : "❌ no integrado"}
                </p>
                {r.motivo_correccion && <p className="text-xs text-text-secondary">Corregido por el observador: {r.motivo_correccion}</p>}
                <Detalle titulo="Detalle de la integración" datos={r.detalle_integracion} />
                {r.integrado_final !== null && (
                  <Corregir etiqueta={r.clave} si="Integrado" no="No integrado" actual={r.integrado_final} ocupado={ocupado}
                    onGuardar={(valor, motivo) => ejecutar(
                      () => studyService.overrideRegistro(activa.id, r.id, { integrado_final: valor, motivo }), "No se pudo corregir el registro.")} />
                )}
              </div>
            ))}
          </div>

          {!cerrada && (
            <div className="space-y-3">
              <button type="button" disabled={!todasFinalizadas || activa.estado !== "en_curso" || ocupado}
                onClick={() => ejecutar(() => studyService.close(activa.id), "No se pudo cerrar el ejercicio.")}
                className="w-full px-3 py-1.5 rounded bg-purple-600 text-white disabled:opacity-40">
                Cerrar ejercicio
              </button>
              {!todasFinalizadas && <p className="text-text-secondary">Se podrá cerrar cuando el participante termine todas las tareas.</p>}
              <details>
                <summary className="cursor-pointer text-text-secondary">Anular el ejercicio</summary>
                <p className="text-text-secondary my-1">Se retira el escenario y los tiempos no cuentan. No se puede deshacer.</p>
                <input aria-label="Motivo de la anulación" value={motivoAnular} placeholder="Motivo (mín. 5 caracteres)"
                  onChange={(e) => setMotivoAnular(e.target.value)} className={`${CAMPO} w-full mb-2`} />
                <button type="button" disabled={ocupado || motivoAnular.trim().length < 5}
                  onClick={() => ejecutar(() => studyService.voidSession(activa.id, motivoAnular.trim()), "No se pudo anular el ejercicio.")}
                  className="px-3 py-1 rounded border border-red-500/50 text-red-400 disabled:opacity-40">
                  Anular ejercicio
                </button>
              </details>
            </div>
          )}
        </aside>
      </div>
    </section>
  )
}

function Detalle({ titulo, datos }: { titulo: string; datos?: Record<string, unknown> | null }) {
  if (!datos) return null
  return (
    <details className="text-xs text-text-secondary">
      <summary className="cursor-pointer">{titulo}</summary>
      <pre className="whitespace-pre-wrap">{JSON.stringify(datos, null, 2)}</pre>
    </details>
  )
}

/** Corrección del observador sobre un resultado automático. El motivo es obligatorio. */
function Corregir({ etiqueta, si, no, actual, ocupado, onGuardar }: {
  etiqueta: string
  si: string
  no: string
  actual: boolean | null
  ocupado: boolean
  onGuardar: (valor: boolean, motivo: string) => void
}) {
  const [valor, setValor] = useState(actual === false ? "no" : "si")
  const [motivo, setMotivo] = useState("")
  return (
    <details className="text-xs">
      <summary className="cursor-pointer text-text-secondary">Corregir {etiqueta}</summary>
      <div className="flex flex-wrap gap-2 items-center pt-1">
        <select aria-label={`Valor corregido de ${etiqueta}`} value={valor} onChange={(e) => setValor(e.target.value)} className={CAMPO}>
          <option value="si">{si}</option>
          <option value="no">{no}</option>
        </select>
        <input aria-label={`Motivo de la corrección de ${etiqueta}`} value={motivo} placeholder="Motivo (mín. 5 caracteres)"
          onChange={(e) => setMotivo(e.target.value)} className={`${CAMPO} w-48`} />
        <button type="button" disabled={ocupado || motivo.trim().length < 5}
          onClick={() => onGuardar(valor === "si", motivo.trim())}
          className="px-2 py-1 rounded border border-border-primary disabled:opacity-40">
          Guardar corrección
        </button>
      </div>
    </details>
  )
}
