export type IncidentStatus = "nuevo" | "en_evaluacion" | "confirmado" | "descartado" | "cerrado" | "under_review" | "monitoring" | "assigned"
export type Severity = "critico" | "alto" | "medio" | "bajo" | "informativo"
export type UnitStatus = "disponible" | "en_ruta" | "asignado" | "fuera_servicio"
export type UnitType = "patrulla" | "brigada" | "dron" | "vehiculo" | "convoy" | "equipo_medico" | "otro"
export type RouteImpactLevel = "sin_impacto" | "bajo" | "medio" | "alto" | "ruta_critica"
export type LayerCategory = "security" | "transporte" | "desastres" | "emergencia" | "inteligencia" | "ambiente" | "infraestructura" | "tactico"

export interface CopIncident {
  id: string
  external_id?: string
  incident_type: string
  title: string
  description?: string
  status: IncidentStatus
  severity: Severity
  confidence: number
  source_system: string
  source_url?: string
  source_name?: string
  location_text?: string
  region?: string
  province?: string
  district?: string
  lat?: number
  lng?: number
  affected_route?: string
  route_impact?: string
  risk_score: number
  operator_notes?: string
  assigned_to?: string
  related_incident_ids: string[]
  evidence_urls: string[]
  tags: string[]
  created_at: string
  updated_at: string
  confirmed_at?: string
  closed_at?: string
  created_by?: string
}

export interface CopIncidentDetail extends CopIncident {
  updates: CopIncidentUpdate[]
  sources: CopIncidentSource[]
  evidence: CopIncidentEvidence[]
}

export interface CopIncidentUpdate {
  id: string
  incident_id: string
  action: string
  description?: string
  previous_severity?: string
  new_severity?: string
  previous_status?: string
  new_status?: string
  operator?: string
  created_at: string
}

export interface CopIncidentSource {
  id: string
  incident_id: string
  source_type: string
  source_name: string
  url?: string
  title?: string
  content_snippet?: string
  published_at?: string
  confidence: number
  is_primary: boolean
}

export interface CopIncidentEvidence {
  id: string
  incident_id: string
  evidence_type: string
  url: string
  description?: string
  uploaded_by?: string
  created_at: string
}

export type LayerRenderType = "marker" | "circle" | "polyline" | "polygon" | "heatmap" | "circle_marker"

export interface LayerStyleConfig {
  color?: string
  fill_color?: string
  fill_opacity?: number
  weight?: number
  opacity?: number
  icon?: string
  icon_size?: number
  radius?: number
  blur?: number
  dash_array?: string
  gradient?: Record<string, string>
}

export interface CopOperationalLayer {
  id: string
  name: string
  description?: string
  category: LayerCategory
  icon?: string
  enabled_by_default: boolean
  order: number
  source_endpoint?: string
  render_type: LayerRenderType
  style_config?: LayerStyleConfig
}

export interface CopOwnUnit {
  id: string
  unit_type: UnitType
  name: string
  call_sign?: string
  status: UnitStatus
  lat?: number
  lng?: number
  region?: string
  assigned_incident_id?: string
  eta_minutes?: number
  distance_km?: number
  operator_name?: string
  operator_contact?: string
  capacity?: string
  equipment: string[]
  last_communication?: string
}

export interface CopCriticalAsset {
  id: string
  asset_type: string
  name: string
  description?: string
  sub_type?: string
  lat: number
  lng: number
  region?: string
  status: string
  capacity?: string
  contact?: string
  tags: string[]
}

export interface CopLayerItem {
  id: string
  layer_id: string
  parent_id?: string | null
  name: string
  description?: string | null
  category?: string | null
  subcategory?: string | null
  lat?: number | null
  lng?: number | null
  geometry?: Record<string, unknown> | null
  properties?: Record<string, unknown> | null
  icon?: string | null
  order: number
  created_at: string
  updated_at: string
}

export interface CopDecisionRecommendation {
  id: string
  incident_id: string
  trigger_type: string
  title: string
  description?: string
  priority: string
  is_applied: boolean
  applied_by?: string
  applied_at?: string
  created_at: string
}

export interface CopGeofence {
  id: string
  name: string
  description?: string
  geofence_type: string
  geometry: string
  region?: string
  is_active: boolean
  alert_on_entry: boolean
  alert_on_exit: boolean
  color?: string
}

export interface CopRouteImpact {
  id: string
  incident_id: string
  route_name: string
  route_type: string
  impact_level: RouteImpactLevel
  description?: string
  affected_from?: string
  affected_to?: string
  alternative_route?: string
  geometry?: string
}

export interface CopKpiData {
  active_incidents: number
  critical_alerts: number
  new_events_last_hour: number
  affected_routes: number
  available_resources: number
  confirmed_incidents: number
  evaluating_incidents: number
  active_hotspots: number
}

export interface CopWsMessage {
  type: "new_incident" | "incident_updated" | "severity_change" | "new_source" | "new_recommendation" | "resource_updated" | "critical_alert"
  data: Record<string, unknown>
  timestamp: string
}

export const SEVERITY_COLORS: Record<Severity, string> = {
  critico: "#EF4444",
  alto: "#F97316",
  medio: "#EAB308",
  bajo: "#3B82F6",
  informativo: "#6B7280",
}

export const SEVERITY_BG: Record<Severity, string> = {
  critico: "#EF444420",
  alto: "#F9731620",
  medio: "#EAB30820",
  bajo: "#3B82F620",
  informativo: "#6B728020",
}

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

export interface SourceEntry {
  id: string
  name: string
  type: string
  url?: string
  reliability_score: number
  is_active: boolean
  last_fetch_at?: string
  created_at: string
}

export interface WatchlistEntry {
  id: string
  name: string
  description?: string
  entity_type: string
  entity_value: string
  risk_threshold: number
  is_active: boolean
  created_by?: string
  created_at: string
}

export interface AlertRuleEntry {
  id: string
  name: string
  description?: string
  rule_type: string
  condition: Record<string, unknown>
  severity: string
  is_active: boolean
  notify_channels: string[]
  cooldown_minutes: number
  last_triggered_at?: string
  created_at: string
}

export interface OperatorActionEntry {
  id: string
  incident_id: string
  event_id?: string
  operator: string
  action: string
  description?: string
  previous_state?: Record<string, unknown>
  new_state?: Record<string, unknown>
  duration_minutes?: number
  result?: string
  created_at: string
}

export const INCIDENT_TYPE_ICONS: Record<string, string> = {
  bloqueo_vial: "🚧",
  sismo: "🌊",
  incendio: "🔥",
  inundacion: "🌊",
  accidente_transito: "🚗",
  protesta: "✊",
  criminalidad: "🔫",
  huaico: "🏔️",
  accidente_aereo: "✈️",
  robo: "💰",
  extorsion: "📞",
  homicidio: "💀",
  violencia: "👊",
  rescate: "🦺",
  materiales_peligrosos: "☣️",
  default: "📍",
}
