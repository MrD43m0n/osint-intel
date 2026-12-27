import { useState } from "react"
import { useLoad } from "../hooks/useLoad"
import { studyService } from "../services/study.service"
import type { StudyResultadoEjercicio } from "../services/study.service"
import {
  INDICADORES, etiquetaCelda, formatoValor, formatoVariacion, variacionEsMejora,
} from "../services/studyIndicators"

type ParEjercicio = { pretest?: StudyResultadoEjercicio; postest?: StudyResultadoEjercicio }

function agruparPorEjercicio(items: StudyResultadoEjercicio[]): Map<string, ParEjercicio> {
  const mapa = new Map<string, ParEjercicio>()
  for (const item of items) {
    const fila = mapa.get(item.ejercicio) ?? {}
    fila[item.fase] = item
    mapa.set(item.ejercicio, fila)
  }
  return mapa
}

/** Indicadores del estudio: resumen por fase, valores por ejercicio, avance, exportación y detalle de sesiones. */
export function StudyIndicatorsPage() {
  const resumen = useLoad(() => studyService.resultsSummary(), [])
  const ejercicios = useLoad(() => studyService.resultsExercises(), [])
  const progreso = useLoad(() => studyService.resultsProgress(), [])
  const sesiones = useLoad(() => studyService.listSessions(), [])
  const [sesionId, setSesionId] = useState<number | null>(null)
  const detalle = useLoad(
    () => studyService.resultsSession(sesionId as number),
    [sesionId],
    sesionId !== null,
  )
  const [errorExportar, setErrorExportar] = useState<string | null>(null)

  const porEjercicio = agruparPorEjercicio(ejercicios.data?.items ?? [])

  const exportar = async (formato: "ancho" | "largo" | "tareas") => {
    setErrorExportar(null)
    try {
      await studyService.downloadCsv(formato)
    } catch {
      setErrorExportar(`No se pudo descargar el CSV ${formato}.`)
    }
  }

  return (
    <div className="p-6 space-y-6 text-text-primary">
      <header className="flex items-center gap-3 flex-wrap">
        <h1 className="text-2xl font-semibold">Indicadores del estudio</h1>
        {resumen.data?.demo && (
          <span className="px-2 py-0.5 rounded bg-yellow-500/20 text-yellow-300 text-sm font-medium">DEMO</span>
        )}
      </header>

      {resumen.error && <p role="alert" className="text-red-400">No se pudo cargar el resumen.</p>}

      <section aria-label="Resumen por indicador" className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        {INDICADORES.map((def) => {
          const valor = resumen.data?.[def.clave]
          const mejora = variacionEsMejora(def.clave, valor?.variacion_pct)
          const color = mejora === null ? "text-text-secondary" : mejora ? "text-green-400" : "text-red-400"
          return (
            <article key={def.clave} className="bg-card-primary border border-border-primary rounded p-4 space-y-2">
              <h2 className="text-sm font-medium">{def.etiqueta}</h2>
              <div className="text-sm text-text-secondary">
                Pretest: <span className="text-text-primary font-mono">{formatoValor(valor?.pretest, def.unidad)}</span>
              </div>
              <div className="text-sm text-text-secondary">
                Postest: <span className="text-text-primary font-mono">{formatoValor(valor?.postest, def.unidad)}</span>
              </div>
              <div className={`text-lg font-semibold ${color}`} aria-label={`Variación ${def.clave}`}>
                {formatoVariacion(valor?.variacion_pct)}
              </div>
              <p className="text-xs text-text-secondary">
                Mejora si {def.mejoraSi === "baja" ? "baja" : "sube"}.
              </p>
            </article>
          )
        })}
      </section>

      {resumen.data && (
        <p className="text-sm text-text-secondary">
          Ejercicios con dato: pretest {resumen.data.n_ejercicios.pretest}, postest {resumen.data.n_ejercicios.postest}.
          Pares completos: {resumen.data.pares_completos}.
        </p>
      )}

      <section aria-label="Valores por ejercicio" className="space-y-2">
        <h2 className="text-lg font-medium">Valores por ejercicio</h2>
        {!ejercicios.data ? (
          <p className="text-text-secondary text-sm">Cargando…</p>
        ) : porEjercicio.size === 0 ? (
          <p className="text-text-secondary text-sm">Todavía no hay sesiones cerradas.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="text-xs w-full">
              <thead>
                <tr className="text-left text-text-secondary">
                  <th className="p-1">Ejercicio</th>
                  <th className="p-1">D1 pre</th><th className="p-1">D2 pre</th><th className="p-1">D3 pre</th><th className="p-1">D4 pre</th>
                  <th className="p-1">D1 post</th><th className="p-1">D2 post</th><th className="p-1">D3 post</th><th className="p-1">D4 post</th>
                  <th className="p-1">Par</th>
                </tr>
              </thead>
              <tbody>
                {[...porEjercicio.entries()].map(([codigo, par]) => {
                  const completo = (par.pretest?.n_sesiones ?? 0) > 0 && (par.postest?.n_sesiones ?? 0) > 0
                  return (
                    <tr key={codigo} className="border-t border-border-primary">
                      <td className="p-1 font-medium">{codigo}</td>
                      {(["pretest", "postest"] as const).flatMap((fase) =>
                        INDICADORES.map((def) => (
                          <td key={`${codigo}-${fase}-${def.clave}`} className="p-1 font-mono">
                            {formatoValor(par[fase]?.[def.clave], def.unidad)}
                          </td>
                        )),
                      )}
                      <td className="p-1">{completo ? "completo" : "incompleto"}</td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <section aria-label="Avance de la recolección" className="space-y-2">
        <h2 className="text-lg font-medium">Avance de la recolección</h2>
        {progreso.data && (
          <p className="text-sm">
            Sesiones cerradas: {progreso.data.realizadas} de {progreso.data.previstas} previstas
          </p>
        )}
        {progreso.data?.ejercicios.map((ej) => (
          <div key={ej.ejercicio} className="overflow-x-auto">
            <table className="text-xs">
              <thead>
                <tr className="text-left text-text-secondary">
                  <th className="p-1">{ej.ejercicio} v{ej.version}</th>
                  {progreso.data?.participantes.map((p) => <th key={p} className="p-1">{p}</th>)}
                </tr>
              </thead>
              <tbody>
                {(["pretest", "postest"] as const).map((fase) => (
                  <tr key={fase} className="border-t border-border-primary">
                    <td className="p-1 font-medium">{fase}</td>
                    {progreso.data?.participantes.map((p) => (
                      <td key={p} className="p-1">{etiquetaCelda(ej.celdas[fase][p])}</td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ))}
      </section>

      <section aria-label="Exportación" className="space-y-2">
        <h2 className="text-lg font-medium">Exportar CSV</h2>
        <div className="flex gap-2 flex-wrap">
          <button type="button" onClick={() => exportar("ancho")}
            className="px-3 py-1 rounded border border-border-primary" aria-label="Descargar CSV ancho">
            Ancho (por ejercicio)
          </button>
          <button type="button" onClick={() => exportar("largo")}
            className="px-3 py-1 rounded border border-border-primary" aria-label="Descargar CSV largo">
            Largo (indicador)
          </button>
          <button type="button" onClick={() => exportar("tareas")}
            className="px-3 py-1 rounded border border-border-primary" aria-label="Descargar CSV de tareas">
            Detalle de tareas
          </button>
        </div>
        {errorExportar && <p role="alert" className="text-red-400 text-sm">{errorExportar}</p>}
      </section>

      <section aria-label="Detalle de una sesión" className="space-y-2">
        <h2 className="text-lg font-medium">Detalle de una sesión</h2>
        <select aria-label="Elegir sesión" value={sesionId ?? ""} className="bg-card-primary border border-border-primary rounded px-2 py-1"
          onChange={(e) => setSesionId(e.target.value === "" ? null : Number(e.target.value))}>
          <option value="">— elegir —</option>
          {(sesiones.data ?? []).map((s) => (
            <option key={s.id} value={s.id}>
              {s.codigo} · {s.fase} · {s.participante_codigo} · {s.estado}
            </option>
          ))}
        </select>
        {detalle.data && (
          <div className="space-y-2 text-sm">
            <div className="flex gap-4 flex-wrap font-mono text-xs">
              {INDICADORES.map((def) => (
                <span key={def.clave}>{def.etiqueta.split(" · ")[0]}: {formatoValor(detalle.data?.indicadores[def.clave], def.unidad)}</span>
              ))}
            </div>
            <ul className="space-y-1">
              {(detalle.data.sesion.tareas ?? []).map((t) => (
                <li key={t.id}>
                  Tarea {t.orden} · {t.tipo} · {t.estado} · correcta: {t.correcta_final === null || t.correcta_final === undefined ? "—" : t.correcta_final ? "sí" : "no"}
                  {t.evaluacion_auto && <span className="text-text-secondary"> · evaluación automática: {t.evaluacion_auto}</span>}
                </li>
              ))}
            </ul>
          </div>
        )}
      </section>
    </div>
  )
}
