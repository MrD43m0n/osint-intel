import { useCallback, useEffect, useRef, useState } from "react"
import { useNavigate } from "react-router-dom"
import { ChevronDown, ChevronUp } from "lucide-react"
import { useAuthStore } from "../../store/useAuthStore"
import { useCopStore } from "../../store/useCopStore"
import { studyService } from "../../services/study.service"
import type { StudySessionTaskView, StudySessionView } from "../../services/study.service"
import {
  MODULOS, desfaseServidorMs, formatoHMS, formatoMS, mensajeError, segundosDesde,
} from "../../services/studyExecution"

const SONDEO_MS = 10_000

/**
 * Panel del participante del postest. Visible sobre cualquier pantalla: el trabajo se hace en los
 * módulos y aquí solo se inicia, se responde y se termina cada tarea. Los tiempos los pone el servidor.
 */
export function StudyTaskPanel() {
  const esAnalista = useAuthStore((s) => s.user?.role === "analyst")
  const navigate = useNavigate()
  const [sesion, setSesion] = useState<StudySessionView | null>(null)
  const [desfase, setDesfase] = useState(0)
  const [relojMs, setRelojMs] = useState(() => Date.now())
  const [abierto, setAbierto] = useState(true)
  const [ocupado, setOcupado] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const estadoPrevio = useRef<string | null>(null)
  // Cada acción invalida los sondeos que ya estaban en camino: su respuesta sería más vieja.
  const turno = useRef(0)
  // `navigate` cambia en cada pantalla; con la referencia, el sondeo no se reinicia al moverse entre módulos.
  const irA = useRef(navigate)
  useEffect(() => { irA.current = navigate }, [navigate])

  const aplicar = useCallback((s: StudySessionView | null) => {
    const antes = estadoPrevio.current
    estadoPrevio.current = s?.estado ?? null
    setSesion(s)
    setRelojMs(Date.now())
    if (s?.ahora) setDesfase(desfaseServidorMs(s.ahora, Date.now()))
    const empieza = antes === "preparada" && s?.estado === "en_curso"
    const termina = antes === "en_curso" && s?.estado !== "en_curso"
    if (empieza || termina) {
      // El escenario acaba de entrar o salir de los módulos: se recarga lo que ya estaba en pantalla.
      irA.current("/cop")
      useCopStore.getState().setSelectedIncident(null)
      useCopStore.getState().fetchAll()
    }
  }, [])

  useEffect(() => {
    if (!esAnalista) return
    let vigente = true
    let sondeo: ReturnType<typeof setInterval> | undefined
    const cargar = async () => {
      const mio = ++turno.current
      try {
        const s = await studyService.mySession()
        if (vigente && mio === turno.current) aplicar(s)
      } catch { /* sin red: se conserva lo mostrado y se reintenta en el siguiente sondeo */ }
    }
    studyService.status().then((st) => {
      if (!vigente || !st.enabled) return
      cargar()
      sondeo = setInterval(cargar, SONDEO_MS)
    }).catch(() => { /* módulo apagado: el panel no existe */ })
    return () => {
      vigente = false
      clearInterval(sondeo)
    }
  }, [esAnalista, aplicar])

  const activo = esAnalista && sesion !== null
  useEffect(() => {
    if (!activo) return
    const id = setInterval(() => setRelojMs(Date.now()), 1000)
    return () => clearInterval(id)
  }, [activo])

  if (!activo) return null

  const ejecutar = async (accion: () => Promise<StudySessionView>, respaldo: string) => {
    turno.current++
    setError(null)
    setOcupado(true)
    try {
      const s = await accion()
      turno.current++
      aplicar(s)
    } catch (err) {
      setError(mensajeError(err, respaldo))
    } finally {
      setOcupado(false)
    }
  }

  const ahoraMs = relojMs + desfase
  const tareas = [...(sesion.tareas ?? [])].sort((a, b) => a.orden - b.orden)
  const tarea = tareas.find((t) => t.estado === "en_curso") ?? tareas.find((t) => t.estado === "pendiente")
  const enCurso = sesion.estado === "en_curso"
  const encabezado = enCurso && tarea
    ? `Tarea ${tarea.orden} de ${tareas.length}`
    : enCurso ? "Tareas terminadas" : "Ejercicio listo"

  return (
    <aside aria-label="Ejercicio del estudio"
      className="fixed bottom-4 right-4 z-[10001] w-80 max-w-[calc(100vw-2rem)] bg-bg-secondary border border-purple-500/60 rounded-xl shadow-2xl text-sm text-text-primary">
      <button type="button" onClick={() => setAbierto(!abierto)} aria-expanded={abierto}
        className="w-full flex items-center justify-between gap-2 px-3 py-2">
        <span className="font-semibold">{sesion.codigo} · {encabezado}{sesion.demo ? " · DEMO" : ""}</span>
        <span className="flex items-center gap-2">
          {tarea?.estado === "en_curso" && tarea.inicio && (
            <span className="font-mono" aria-label="Tiempo de la tarea">{formatoMS(segundosDesde(tarea.inicio, ahoraMs))}</span>
          )}
          {abierto ? <ChevronDown className="w-4 h-4" /> : <ChevronUp className="w-4 h-4" />}
        </span>
      </button>

      {abierto && (
        <div className="border-t border-border p-3 space-y-3 max-h-[60vh] overflow-y-auto">
          {error && <div role="alert" className="text-red-400">{error}</div>}

          {!enCurso && (
            <>
              <p className="font-medium">{sesion.titulo}</p>
              <p className="text-text-secondary">{sesion.escenario}</p>
              <p className="text-text-secondary">
                Harás {tareas.length} tareas en los módulos de la plataforma. El tiempo se mide solo.
              </p>
              <button type="button" disabled={ocupado}
                onClick={() => ejecutar(() => studyService.start(sesion.id), "No se pudo iniciar el ejercicio.")}
                className="w-full px-3 py-1.5 rounded-lg bg-purple-600 text-white disabled:opacity-50">
                Iniciar ejercicio
              </button>
            </>
          )}

          {enCurso && tarea && (
            <TareaActual key={`${tarea.id}-${tarea.estado}`} tarea={tarea} ocupado={ocupado}
              onIr={(ruta) => navigate(ruta)}
              onIniciar={() => ejecutar(() => studyService.startTask(sesion.id, tarea.id), "No se pudo iniciar la tarea.")}
              onTerminar={(datos) => ejecutar(() => studyService.finishTask(sesion.id, tarea.id, datos), "No se pudo terminar la tarea.")}
            />
          )}

          {enCurso && !tarea && <p>Terminaste todas las tareas. Avisa a la persona que observa para que cierre el ejercicio.</p>}

          {enCurso && sesion.inicio && (
            <p className="text-xs text-text-secondary">Tiempo del ejercicio: {formatoHMS(segundosDesde(sesion.inicio, ahoraMs))}</p>
          )}
        </div>
      )}
    </aside>
  )
}

function TareaActual({ tarea, ocupado, onIr, onIniciar, onTerminar }: {
  tarea: StudySessionTaskView
  ocupado: boolean
  onIr: (ruta: string) => void
  onIniciar: () => void
  onTerminar: (datos: { incompleta: boolean; motivo?: string; respuesta?: string }) => void
}) {
  const [respuesta, setRespuesta] = useState("")
  const [incompleta, setIncompleta] = useState(false)
  const [motivo, setMotivo] = useState("")
  const modulo = tarea.modulo ? MODULOS[tarea.modulo] : undefined
  const esConsulta = tarea.accion === "consulta"

  if (tarea.estado === "pendiente") {
    return (
      <>
        <p>Pulsa «Iniciar tarea» para ver qué hay que hacer. Lo que hagas antes de iniciarla no cuenta.</p>
        <button type="button" disabled={ocupado} onClick={onIniciar}
          className="w-full px-3 py-1.5 rounded-lg bg-purple-600 text-white disabled:opacity-50">
          Iniciar tarea
        </button>
      </>
    )
  }

  const listo = incompleta ? motivo.trim().length >= 5 : !esConsulta || respuesta.trim() !== ""
  return (
    <>
      <p className="font-medium">{tarea.instruccion}</p>
      {tarea.guia && <p className="text-text-secondary">{tarea.guia}</p>}
      {modulo && (
        <button type="button" onClick={() => onIr(modulo.ruta)} className="underline text-purple-300">
          Ir a {modulo.nombre}
        </button>
      )}

      {esConsulta && !incompleta && (tarea.opciones?.length ? (
        <fieldset className="space-y-1">
          <legend className="text-text-secondary mb-1">Respuesta</legend>
          {tarea.opciones.map((o) => (
            <label key={o} className="flex items-center gap-2">
              <input type="radio" name={`respuesta-${tarea.id}`} checked={respuesta === o} onChange={() => setRespuesta(o)} />
              {o}
            </label>
          ))}
        </fieldset>
      ) : (
        <label className="grid gap-1">
          Respuesta (número)
          <input type="number" step="any" value={respuesta} onChange={(e) => setRespuesta(e.target.value)}
            className="bg-bg-primary border border-border rounded-lg px-2 py-1" />
        </label>
      ))}

      <label className="flex items-center gap-2 text-text-secondary">
        <input type="checkbox" checked={incompleta} onChange={(e) => setIncompleta(e.target.checked)} />
        No pude completarla
      </label>
      {incompleta && (
        <input aria-label="Motivo" value={motivo} placeholder="Motivo (mínimo 5 caracteres)"
          onChange={(e) => setMotivo(e.target.value)}
          className="w-full bg-bg-primary border border-border rounded-lg px-2 py-1" />
      )}
      <button type="button" disabled={ocupado || !listo}
        onClick={() => onTerminar(incompleta
          ? { incompleta: true, motivo: motivo.trim() }
          : { incompleta: false, respuesta: esConsulta ? respuesta.trim() : undefined })}
        className="w-full px-3 py-1.5 rounded-lg bg-purple-600 text-white disabled:opacity-50">
        Terminé
      </button>
    </>
  )
}
