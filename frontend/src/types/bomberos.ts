export interface BomberoIncident {
  id: string
  fecha: string
  direccion: string
  distrito: string
  lat: number | null
  lng: number | null
  tipo: string
  detalle: string
  estado: string
  maquinas: string[]
  tiene_mapa: boolean
}

export interface BomberoVehicle {
  Codigo: string
  TipoVehiculo: string
  Cantidad: number
}

export interface BomberoResponse {
  incidents: BomberoIncident[]
  total: number
  total_raw: number
}
