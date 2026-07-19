import { api } from "../utils/api"

export interface SitrepReport {
  id: string
  title: string
  report_type: string
  generated_by: string
  incident_id?: string
  event_ids: string[]
  data_json: Record<string, unknown>
  summary?: string
  risk_level?: string
  avg_risk_score: number
  max_risk_score: number
  total_events: number
  is_published: boolean
  published_at?: string
  created_at: string
}

export interface SitrepSummary {
  id: string
  title: string
  report_type: string
  risk_level?: string
  total_events: number
  created_at: string
}

export const sitrepService = {
  listReports: (reportType?: string, limit = 20) => {
    const qs = new URLSearchParams()
    if (reportType) qs.set("report_type", reportType)
    qs.set("limit", String(limit))
    return api.get<SitrepReport[]>(`/sitrep/reports${qs.toString() ? `?${qs}` : ""}`)
  },

  getReport: (id: string) => api.get<SitrepReport>(`/sitrep/reports/${id}`),

  getReportText: (id: string) =>
    api.get<{ text: string; id: string; title: string }>(`/sitrep/reports/${id}/text`),

  downloadPdf: (id: string) => api.downloadFile(`/sitrep/reports/${id}/pdf`, `sitrep_${id}.txt`),

  generate: (scope: string, region?: string, threatType?: string, incidentId?: string) => {
    const qs = new URLSearchParams({ scope })
    if (region) qs.set("region", region)
    if (threatType) qs.set("threat_type", threatType)
    if (incidentId) qs.set("incident_id", incidentId)
    return api.post<SitrepReport>(`/sitrep/generate?${qs}`)
  },
}
