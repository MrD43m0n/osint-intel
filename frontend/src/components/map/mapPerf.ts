/**
 * Ajustes de rendimiento compartidos por todos los MapContainer.
 *
 * Contexto medido desde este servidor: ~350 ms por tile de Esri (con
 * keep-alive) y el navegador cachea 24 h (`Cache-Control: max-age=86400`).
 * O sea que la lentitud solo afecta la primera carga; por eso conviene
 * recortar la cantidad de peticiones iniciales en vez de/idempotentemente
 * cachear en el cliente.
 */
export const MAP_PERF = {
  /** dibuja vectores y polilineas en canvas en vez de crear nodos DOM */
  preferCanvas: true,
  /** quita la animacion de fade por tile: cada tile animado es un repintado extra */
  fadeAnimation: false,
  worldCopyJump: true,
  zoomAnimation: true,
} as const

export const BASE_TILE_PERF = {
  /** con 350 ms/tile, prefetchear 2 tiles extra por lado desperdicia peticiones */
  keepBuffer: 1,
  /** la base se actualiza mientras se panea para que no se vea el hueco */
  updateWhenIdle: false,
} as const

export const LABEL_TILE_PERF = {
  /**
   * los rotulos son de baja prioridad: se piden solo cuando el mapa se queda
   * quieto, así no se duplica el trafico de tiles mientras el usuario navega.
   */
  updateWhenIdle: true,
  updateWhenZooming: false,
  keepBuffer: 0,
} as const
