import { api } from "../utils/api"
import type {
  CopIncident, CopIncidentDetail, CopKpiData,
  CopOperationalLayer, CopOwnUnit, CopCriticalAsset, CopGeofence,
  CopRouteImpact, CopDecisionRecommendation, CopLayerItem,
} from "../types/cop"

export interface IncidentListResponse {
  incidents: CopIncident[]
  total: number
  page: number
  page_size: number
}

export interface NearbyResource {
  id: string
  name: string
  unit_type: string
  status: string
  lat?: number
  lng?: number
  distance_km: number
  eta_minutes?: number
  call_sign?: string
  operator_name?: string
}

export const c2Service = {
  getKpis: () => api.get<CopKpiData>("/c2/kpis"),

  listIncidents: (params?: {
    skip?: number
    limit?: number
    incident_type?: string
    severity?: string
    status?: string
    region?: string
    search?: string
    time_range?: string
    min_severity?: string
  }) => {
    const qs = new URLSearchParams()
    if (params) {
      Object.entries(params).forEach(([k, v]) => { if (v) qs.set(k, String(v)) })
    }
    return api.get<IncidentListResponse>(`/c2/incidents${qs.toString() ? `?${qs}` : ""}`)
  },

  getIncident: (id: string) => api.get<CopIncidentDetail>(`/c2/incidents/${id}`),

  createIncident: (data: Partial<CopIncident>) => api.post<CopIncident>("/c2/incidents", data),

  updateIncident: (id: string, data: Partial<CopIncident>) => api.patch<CopIncident>(`/c2/incidents/${id}`, data),
  deleteIncident: (id: string) => api.delete(`/c2/incidents/${id}`),
  restoreIncident: (id: string) => api.post(`/c2/incidents/${id}/restore`),
  listDeletedIncidents: () => api.get<{ incidents: CopIncident[]; total: number }>('/c2/incidents/deleted'),

  confirmIncident: (id: string) => api.post<CopIncident>(`/c2/incidents/${id}/confirm`),

  discardIncident: (id: string) => api.post<CopIncident>(`/c2/incidents/${id}/discard`),

  closeIncident: (id: string) => api.post<CopIncident>(`/c2/incidents/${id}/close`),

  assignIncident: (incidentId: string, assignedTo: string) =>
    api.post(`/c2/incidents/${incidentId}/assign?assigned_to=${encodeURIComponent(assignedTo)}`),

  getTimeline: (incidentId: string) => api.get(`/c2/incidents/${incidentId}/timeline`),

  getSources: (incidentId: string) => api.get(`/c2/incidents/${incidentId}/sources`),

  getEvidence: (incidentId: string) => api.get(`/c2/incidents/${incidentId}/evidence`),

  getLayers: () => api.get<CopOperationalLayer[]>("/c2/layers"),
  createLayer: (data: Partial<CopOperationalLayer>) =>
    api.post<CopOperationalLayer>("/c2/layers", data),
  updateLayer: (id: string, data: Partial<CopOperationalLayer>) =>
    api.put<CopOperationalLayer>(`/c2/layers/${id}`, data),
  deleteLayer: (id: string) => api.delete(`/c2/layers/${id}`),

  listLayerItems: (layerId: string) => api.get<CopLayerItem[]>(`/c2/layers/${layerId}/items`),
  createLayerItem: (layerId: string, data: Partial<CopLayerItem>) => api.post<CopLayerItem>(`/c2/layers/${layerId}/items`, data),
  updateLayerItem: (layerId: string, itemId: string, data: Partial<CopLayerItem>) => api.put<CopLayerItem>(`/c2/layers/${layerId}/items/${itemId}`, data),
  deleteLayerItem: (layerId: string, itemId: string) => api.delete(`/c2/layers/${layerId}/items/${itemId}`),

  listResources: (params?: { status?: string; unit_type?: string }) => {
    const qs = new URLSearchParams()
    if (params?.status) qs.set("status", params.status)
    if (params?.unit_type) qs.set("unit_type", params.unit_type)
    return api.get<CopOwnUnit[]>(`/c2/resources${qs.toString() ? `?${qs}` : ""}`)
  },

  createResource: (data: Partial<CopOwnUnit>) => api.post<CopOwnUnit>("/c2/resources", data),

  updateResource: (id: string, data: Partial<CopOwnUnit>) =>
    api.patch<CopOwnUnit>(`/c2/resources/${id}`, data),

  assignResource: (resourceId: string, incidentId: string) =>
    api.post(`/c2/resources/${resourceId}/assign?incident_id=${incidentId}`),

  getNearbyResources: (lat: number, lng: number, radiusKm?: number, unitType?: string) => {
    const qs = new URLSearchParams({ lat: String(lat), lng: String(lng) })
    if (radiusKm) qs.set("radius_km", String(radiusKm))
    if (unitType) qs.set("unit_type", unitType)
    return api.get<NearbyResource[]>(`/c2/resources/nearby?${qs}`)
  },

  listCriticalAssets: (params?: { asset_type?: string; region?: string }) => {
    const qs = new URLSearchParams()
    if (params?.asset_type) qs.set("asset_type", params.asset_type)
    if (params?.region) qs.set("region", params.region)
    return api.get<CopCriticalAsset[]>(`/c2/critical-assets${qs.toString() ? `?${qs}` : ""}`)
  },
  createCriticalAsset: (data: Partial<CopCriticalAsset>) =>
    api.post<CopCriticalAsset>("/c2/critical-assets", data),
  updateCriticalAsset: (id: string, data: Partial<CopCriticalAsset>) =>
    api.put<CopCriticalAsset>(`/c2/critical-assets/${id}`, data),
  deleteCriticalAsset: (id: string) => api.delete(`/c2/critical-assets/${id}`),

  listGeofences: () => api.get<CopGeofence[]>("/c2/geofences"),
  updateGeofence: (id: string, data: Partial<CopGeofence>) => api.put<CopGeofence>(`/c2/geofences/${id}`, data),
  deleteGeofence: (id: string) => api.delete(`/c2/geofences/${id}`),

  listRouteImpacts: () => api.get<CopRouteImpact[]>("/c2/route-impacts"),

  getRecommendations: (incidentId: string) =>
    api.get<CopDecisionRecommendation[]>(`/c2/recommendations/${incidentId}`),

  dismissRecommendation: (recommendationId: string) =>
    api.post<CopDecisionRecommendation>(`/c2/recommendations/${recommendationId}/dismiss`),

  getGlobalTimeline: (limit = 100) => api.get(`/c2/timeline?limit=${limit}`),

  getCorrelationGroups: (limit = 20) =>
    api.get<CorrelationGroupItem[]>(`/c2/correlation/groups?limit=${limit}`),
  runCorrelation: (timeWindowMinutes = 120, distanceKm = 10, minSimilarity = 0.45) =>
    api.post(`/c2/correlation/run?time_window_minutes=${timeWindowMinutes}&distance_km=${distanceKm}&min_similarity=${minSimilarity}`),
  mergeCorrelationGroup: (groupId: string) =>
    api.post(`/c2/correlation/merge?group_id=${groupId}`),

  getDecisions: (incidentId?: string, limit = 50) => {
    const qs = new URLSearchParams()
    if (incidentId) qs.set("incident_id", incidentId)
    qs.set("limit", String(limit))
    return api.get<DecisionLogEntry[]>(`/c2/decisions?${qs}`)
  },

  getIngestionStatus: () => api.get("/c2/ingestion/status"),
}

export interface DecisionLogEntry {
  id: string
  incident_id: string
  decision_type: string
  title: string
  description?: string
  operator?: string
  previous_state?: unknown
  new_state?: unknown
  risk_score_before?: number
  risk_score_after?: number
  duration_minutes?: number
  result?: string
  created_at: string
}

export interface CorrelationGroupItem {
  id: string
  correlation_score: number
  event_ids: string[]
  incident_ids: string[]
  main_incident_id?: string | null
  primary_type?: string | null
  primary_location?: string | null
  source_count: number
  time_span_minutes?: number | null
  is_consolidated: boolean
  created_at: string
}
