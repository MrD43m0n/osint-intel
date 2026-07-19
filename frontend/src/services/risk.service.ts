import { api } from "../utils/api"

export interface RiskEvaluationResponse {
  incident_id: string
  risk_score: number
  severity: string
  confidence: number
  risk_summary: string
  recommendation: string
  signals: Record<string, { score: number; weight: number; reason: string; evidence: string[] }>
}

export interface RiskDetailResponse {
  incident_id: string
  risk_score: number
  severity: string
  confidence: number
  risk_summary: string
  recommendation: string
  components: Record<string, number>
  signals: RiskSignal[]
  updated_at: string
}

export interface RiskSignal {
  signal_name: string
  score: number
  weight: number
  reason: string
  evidence: string[]
}

export interface Hotzone {
  lat: number
  lng: number
  region?: string
  province?: string
  district?: string
  incident_count: number
  avg_risk_score: number
  max_severity: string
  top_types: string[]
}

export interface CampaignDetection {
  id: string
  campaign_risk: string
  coordinated_behavior_score: number
  event_ids: string[]
  incident_ids: string[]
  narrative_cluster?: string
  source_count: number
  reason?: string
  recommended_action?: string
  is_reviewed: boolean
}

export interface CorrelationGroup {
  id: string
  correlation_score: number
  event_ids: string[]
  incident_ids: string[]
  main_incident_id?: string
  primary_type?: string
  primary_location?: string
  source_count: number
  time_span_minutes?: number
  is_consolidated: boolean
  created_at: string
}

export const riskService = {
  evaluateRisk: (incidentId: string) =>
    api.post<RiskEvaluationResponse>(`/c2/risk/evaluate/${incidentId}`),

  getRiskDetail: (incidentId: string) =>
    api.get<RiskDetailResponse>(`/c2/risk/${incidentId}`),

  getHotzones: (minRisk = 30) =>
    api.get<Hotzone[]>(`/c2/risk/hotzones?min_risk=${minRisk}`),

  runCorrelation: (timeWindowMinutes = 120, distanceKm = 10, minSimilarity = 0.45) =>
    api.post<{ groups_created: number; groups: CorrelationGroup[] }>(
      `/c2/correlation/run?time_window_minutes=${timeWindowMinutes}&distance_km=${distanceKm}&min_similarity=${minSimilarity}`
    ),

  listCorrelationGroups: (isConsolidated?: boolean) => {
    const qs = isConsolidated !== undefined ? `?is_consolidated=${isConsolidated}` : ""
    return api.get<CorrelationGroup[]>(`/c2/correlation/groups${qs}`)
  },

  getCorrelationGroup: (groupId: string) =>
    api.get<CorrelationGroup>(`/c2/correlation/groups/${groupId}`),

  mergeGroup: (groupId: string) =>
    api.post<{ incident_id: string; title: string }>(`/c2/correlation/merge?group_id=${groupId}`),

  listCampaigns: () =>
    api.get<CampaignDetection[]>("/c2/campaigns"),

  getAlerts: (severity?: string) => {
    const qs = severity ? `?severity=${severity}` : ""
    return api.get(`/c2/alerts${qs}`)
  },

  getGraph: (incidentId?: string, entityId?: string) => {
    const qs = new URLSearchParams()
    if (incidentId) qs.set("incident_id", incidentId)
    if (entityId) qs.set("entity_id", entityId)
    return api.get(`/c2/graph${qs.toString() ? `?${qs}` : ""}`)
  },

  getDecisions: (incidentId?: string) => {
    const qs = incidentId ? `?incident_id=${incidentId}` : ""
    return api.get(`/c2/decisions${qs}`)
  },
}
