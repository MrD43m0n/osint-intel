// Bandera de funcionalidades visibles en la interfaz.
// Datacrim (Mapa del Delito) está oculto: su fuente ArcGIS del INEI no responde (G12, 2026-12-26).
// Para mostrarlo otra vez, poner DATACRIM_ENABLED = true cuando la fuente vuelva a responder.
export const DATACRIM_ENABLED = false

// Página a la que se redirige la raíz y las rutas desconocidas.
export const DEFAULT_PAGE = DATACRIM_ENABLED ? "mapadelito" : "cop"
