import { api } from "../utils/api"

export interface LayerGeoFeature {
  id?: string
  lat?: number
  lng?: number
  name?: string
  description?: string
  radius?: number
  intensity?: number
  coordinates?: [number, number][]
  value?: number
  [key: string]: unknown
}

export const layerDataService = {
  async fetchData(endpoint: string): Promise<LayerGeoFeature[]> {
    try {
      return await api.get<LayerGeoFeature[]>(endpoint)
    } catch {
      return []
    }
  },
}
