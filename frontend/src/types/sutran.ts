export interface SutranAlerta {
  id: number
  estado: string
  motivo: string
  evento: string
  afectacion: string
  nombre_carretera: string
  codigo_via: string
  ubigeo: string
  fecha_evento: string
  fecha_actualizacion: string
  fuente: string
  tipo_alerta: string
  visualizacion: string
  alerta_activa_24h: string
  cant_pasajeros: number
  cant_mercancias: number
  latitud: number
  longitud: number
  tipo_estado: "normal" | "restringido" | "interrumpido"
}

export interface SutranAlertasResponse {
  normal: SutranAlerta[]
  restringido: SutranAlerta[]
  interrumpido: SutranAlerta[]
  fecha_hora_actualizacion: string
  numeros: {
    num_alertas_normal: number
    num_alertas_restringido: number
    num_alertas_interrumpido: number
  }
  total_alertas: number
}

export interface SutranGeoFeature {
  type: string
  properties: Record<string, unknown>
  geometry: {
    type: string
    coordinates: number[]
  }
}
