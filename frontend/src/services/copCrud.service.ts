import { api } from "../utils/api"

export interface RouteImpact {
  id: string
  incident_id?: string | null
  route_name: string
  route_type: string
  impact_level: string
  description?: string | null
  affected_from?: string | null
  affected_to?: string | null
  alternative_route?: string | null
  geometry?: string | null
  created_at?: string
  updated_at?: string
  deleted_at?: string | null
}

export interface Recommendation {
  id: string
  incident_id: string
  trigger_type: string
  title: string
  description?: string | null
  priority: string
  is_applied: boolean
  applied_by?: string | null
  applied_at?: string | null
  created_at?: string
  updated_at?: string
  deleted_at?: string | null
}

export interface Alert {
  id: number
  event_id?: number | null
  severity: string
  message: string
  risk_score: number
  status?: string | null
  reviewed_at?: string | null
  created_at?: string
  updated_at?: string
  deleted_at?: string | null
}

export interface CorrelationGroup {
  id: string
  correlation_score: number
  event_ids: string[]
  incident_ids: string[]
  main_incident_id?: string | null
  primary_type?: string | null
  primary_location?: string | null
  narrative_keywords: string[]
  source_count: number
  time_span_minutes?: number | null
  is_consolidated: boolean
  created_at?: string
  updated_at?: string
  deleted_at?: string | null
}

type Id = string | number

export type CrudRow = Record<string, unknown> & { id: string | number; deleted_at?: string | null }

function unwrap(res: unknown): CrudRow[] {
  const data = res as Record<string, unknown>
  const arr = data && Array.isArray(data.alerts) ? data.alerts : res
  return arr as CrudRow[]
}

export const routeImpactsService = {
  list: (includeDeleted = false) =>
    api
      .get<RouteImpact[]>(`/c2/route-impacts${includeDeleted ? "?include_deleted=true" : ""}`)
      .then(unwrap),
  create: (d: Partial<RouteImpact>) => api.post<RouteImpact>("/c2/route-impacts", d),
  update: (id: Id, d: Partial<RouteImpact>) =>
    api.patch<RouteImpact>(`/c2/route-impacts/${id}`, d),
  remove: (id: Id) => api.delete<void>(`/c2/route-impacts/${id}`),
  restore: (id: Id) => api.post<RouteImpact>(`/c2/route-impacts/${id}/restore`),
}

export const recommendationsService = {
  list: (includeDeleted = false) =>
    api
      .get<Recommendation[]>(
        `/c2/recommendations?limit=200${includeDeleted ? "&include_deleted=true" : ""}`,
      )
      .then(unwrap),
  create: (d: Partial<Recommendation>) =>
    api.post<Recommendation>("/c2/recommendations", d),
  update: (id: Id, d: Partial<Recommendation>) =>
    api.patch<Recommendation>(`/c2/recommendations/${id}`, d),
  remove: (id: Id) => api.delete<void>(`/c2/recommendations/${id}`),
  restore: (id: Id) => api.post<Recommendation>(`/c2/recommendations/${id}/restore`),
}

export const alertsService = {
  list: (includeDeleted = false) => {
    const qs = new URLSearchParams({ limit: "200", status: "" })
    if (includeDeleted) qs.set("include_deleted", "true")
    return api
      .get<unknown>(`/alerts?${qs}`)
      .then(unwrap)
  },
  create: (d: Partial<Alert>) => api.post<Alert>("/alerts", d),
  update: (id: Id, d: Partial<Alert>) => api.patch<Alert>(`/alerts/${id}`, d),
  remove: (id: Id) => api.delete<void>(`/alerts/${id}`),
  restore: (id: Id) => api.post<Alert>(`/alerts/${id}/restore`),
}

export const correlationGroupsService = {
  list: (includeDeleted = false) =>
    api
      .get<CorrelationGroup[]>(
        `/c2/correlation/groups?limit=200${includeDeleted ? "&include_deleted=true" : ""}`,
      )
      .then(unwrap),
  create: (d: Partial<CorrelationGroup>) =>
    api.post<CorrelationGroup>("/c2/correlation/groups", d),
  update: (id: Id, d: Partial<CorrelationGroup>) =>
    api.patch<CorrelationGroup>(`/c2/correlation/groups/${id}`, d),
  remove: (id: Id) => api.delete<void>(`/c2/correlation/groups/${id}`),
  restore: (id: Id) => api.post<CorrelationGroup>(`/c2/correlation/groups/${id}/restore`),
}
