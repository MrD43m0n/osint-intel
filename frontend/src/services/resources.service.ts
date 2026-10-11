import { api } from "../utils/api"

export interface Resource {
  id: string
  name: string
  unit_type: string
  call_sign?: string
  status: string
  lat?: number
  lng?: number
  region?: string
  operator_name?: string
  operator_contact?: string
  eta_minutes?: number
  capacity?: string
  equipment: string[]
  assigned_incident_id?: string
  last_communication?: string
  created_at?: string
  updated_at?: string
  deleted_at?: string | null
}

export const resourcesService = {
  list: (params?: { status?: string; unit_type?: string; include_deleted?: boolean }) => {
    const qs = new URLSearchParams()
    if (params?.status) qs.set("status", params.status)
    if (params?.unit_type) qs.set("unit_type", params.unit_type)
    if (params?.include_deleted) qs.set("include_deleted", "true")
    return api.get<Resource[]>(`/c2/resources${qs.toString() ? `?${qs}` : ""}`)
  },

  create: (data: Partial<Resource>) => api.post<Resource>("/c2/resources", data),

  update: (id: string, data: Partial<Resource>) =>
    api.patch<Resource>(`/c2/resources/${id}`, data),

  remove: (id: string) => api.delete<void>(`/c2/resources/${id}`),

  restore: (id: string) => api.post<Resource>(`/c2/resources/${id}/restore`),

  assign: (resourceId: string, incidentId: string) =>
    api.post<{ ok: boolean }>(`/c2/resources/${resourceId}/assign?incident_id=${incidentId}`),

  getNearby: (lat: number, lng: number, radiusKm = 10, unitType?: string) => {
    const qs = new URLSearchParams({ lat: String(lat), lng: String(lng), radius_km: String(radiusKm) })
    if (unitType) qs.set("unit_type", unitType)
    return api.get(`/c2/resources/nearby?${qs}`)
  },
}
