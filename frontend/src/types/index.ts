export type RiskLevel = "critico" | "alto" | "medio" | "bajo" | "informativo"

export type EventType =
  | "security"
  | "natural_disaster"
  | "social_event"
  | "organizational_event"
  | "general"

export type SourceType = "twitter" | "news" | "blog" | "youtube" | "rss"

export interface Alert {
  id: string | number
  event_id: number
  title: string
  message: string
  location: string
  severity: string
  risk_score: number
  status: string
  created_at: string | Date
  is_spike: boolean
}

export interface IntelEvent {
  id: number
  title: string
  type: EventType
  summary: string
  location: string | null
  lat?: number
  lng?: number
  risk_score: number
  risk_level: RiskLevel
  mentions_count: number
  source_diversity: number
  spike_score: number
  is_spike: boolean
  created_at: string | Date
  last_updated_at: string | Date
  entities: {
    PERSON: string[]
    ORG: string[]
    GPE: string[]
    LOC: string[]
  } | null
}

export interface KPIMetric {
  label: string
  value: number
  change: number
  trend: "up" | "down" | "stable"
  color: string
}

export interface ActivityData {
  hour: string
  events: number
  alerts: number
}

export interface EventTypeData {
  name: string
  value: number
  color: string
}

export interface SourceData {
  name: string
  count: number
  trend: number
  icon: string
}

export interface Entity {
  name: string
  type: string
  mentions: number
  risk_score: number
}
