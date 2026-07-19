export interface CrimePoint {
  lat: number
  lng: number
  department: string
  province: string
  district: string
  generic: string
  specific: string
  modality: string
}

export interface CrimeAggregation {
  name: string
  count: number
}

export interface CrimeHeatmapResponse {
  points: CrimePoint[]
  aggregation: Record<string, number>
  total: number
  year: number
  crime_type: string
  crime_type_name: string
}

export interface CrimeAggregatedResponse {
  departments: CrimeAggregation[]
  total: number
  year: number
  crime_type: string
  crime_type_name: string
}

export interface CrimeTypeInfo {
  id: string
  name: string
}

export interface YearTotal {
  year: number
  total: number
  crime_types: Record<string, number>
}
