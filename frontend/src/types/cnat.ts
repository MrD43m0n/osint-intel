export interface CnatEvento {
  id: number
  codigo: string
  fecha: string
  tipo: string
  fuente: string
  referencia: string
  magnitud: number
  profundidad: number | null
  latitud: number
  longitud: number
  region?: string
  evaluacion: string
  mode_tsunami: string
  imagen: string
  id_evaluation: string
  created_at: string
  updated_at: string
}

export interface CnatEventosResponse {
  eventos: CnatEvento[]
}

export interface CnatTsunamiResponse {
  tsunami: CnatEvento[]
}
