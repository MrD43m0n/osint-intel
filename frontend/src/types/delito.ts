export interface DelitoPoint {
  lat: number
  lng: number
  department: string
  province: string
  district: string
  generic: string
  specific: string
  modality: string
}

export interface DelitoResponse {
  points: DelitoPoint[]
  aggregation: Record<string, number>
  total: number
  year: number
  crime_type: string
  crime_type_name: string
}

export interface DelitoCrimeType {
  id: string
  name: string
}
