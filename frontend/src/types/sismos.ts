export interface SismoReporte {
  codigo: string
  latitud: number
  longitud: number
  magnitud: number
  profundidad: number
  referencia: string
  fecha_local: string
  hora_local: string
  intensidad: string
  mapa_url: string
  informe_url: string
  tipomagnitud: string
  idlistasismos?: number
  numero_reporte?: number
  publicado?: number
  createdAt?: string
}

export interface SismoUltimo {
  id: number
  codigo: string
  numero: number
  fecha_hora: string
  magnitud: number
  referencia: string
  latitud: number
  longitud: number
  profundidad: number
  intensidades: string
  tipo_evento: string
  created_at: string
  simulacro: number
  mapa_sismico_url: string
  mapa_acelerometrico_url: string
}

export interface SismoReportesResponse {
  reportes: SismoReporte[]
}
