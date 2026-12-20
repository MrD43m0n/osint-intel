import { useCallback, useEffect, useState } from "react"

interface LoadState<T> {
  requestKey: string
  data: T | undefined
  error: unknown
}

/**
 * Carga datos al montar y cada vez que cambian `deps` (PR-34).
 *
 * El efecto sólo lanza la petición; el estado se escribe dentro del callback de respuesta,
 * nunca de forma síncrona en el cuerpo del efecto (regla react-hooks/set-state-in-effect).
 * `loading` es true mientras la petición de la clave actual no ha respondido; los datos
 * anteriores se conservan durante la recarga. Las respuestas obsoletas se descartan.
 */
export function useLoad<T>(load: () => Promise<T>, deps: readonly unknown[], enabled = true) {
  const depsKey = JSON.stringify(deps)
  const [reloadTick, setReloadTick] = useState(0)
  const requestKey = `${depsKey}#${reloadTick}`
  const [state, setState] = useState<LoadState<T>>({ requestKey: "", data: undefined, error: null })

  useEffect(() => {
    if (!enabled) return
    let active = true
    load().then(
      (data) => { if (active) setState({ requestKey, data, error: null }) },
      (error) => { if (active) setState({ requestKey, data: undefined, error }) },
    )
    return () => { active = false }
    // `load` cambia de identidad en cada render; la clave de dependencias serializada controla la recarga.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [requestKey, enabled])

  const reload = useCallback(() => setReloadTick((t) => t + 1), [])

  return {
    data: state.data,
    error: state.error,
    // Deshabilitado: no hay petición pendiente y se conservan los datos anteriores.
    loading: enabled && state.requestKey !== requestKey,
    reload,
  }
}
