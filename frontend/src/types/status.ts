export const IncidentStatus = {
  DRAFT: "draft",
  DETECTED: "detected",
  CONFIRMED: "confirmed",
  ASSIGNED: "assigned",
  IN_PROGRESS: "in_progress",
  RESOLVED: "resolved",
  CLOSED: "closed",
  DISCARDED: "discarded",
} as const
export type IncidentStatus = (typeof IncidentStatus)[keyof typeof IncidentStatus]

export const INCIDENT_STATUS_LEGACY_MAP: Record<string, IncidentStatus> = {
  nuevo: IncidentStatus.DETECTED,
  en_evaluacion: IncidentStatus.ASSIGNED,
  undero_review: IncidentStatus.ASSIGNED,
  confirmado: IncidentStatus.CONFIRMED,
  asignado: IncidentStatus.ASSIGNED,
  en_progreso: IncidentStatus.IN_PROGRESS,
  descartado: IncidentStatus.DISCARDED,
  cerrado: IncidentStatus.CLOSED,
}

export const INCIDENT_STATUS_TO_LEGACY: Record<IncidentStatus, string> = {
  [IncidentStatus.DRAFT]: "nuevo",
  [IncidentStatus.DETECTED]: "nuevo",
  [IncidentStatus.CONFIRMED]: "confirmado",
  [IncidentStatus.ASSIGNED]: "asignado",
  [IncidentStatus.IN_PROGRESS]: "en_progreso",
  [IncidentStatus.RESOLVED]: "confirmado",
  [IncidentStatus.CLOSED]: "cerrado",
  [IncidentStatus.DISCARDED]: "descartado",
}

export const TaskStatus = {
  PENDING: "pending",
  ASSIGNED: "assigned",
  IN_PROGRESS: "in_progress",
  BLOCKED: "blocked",
  COMPLETED: "completed",
  CANCELLED: "cancelled",
} as const
export type TaskStatus = (typeof TaskStatus)[keyof typeof TaskStatus]

export const TASK_STATUS_TO_LEGACY: Record<TaskStatus, string> = {
  [TaskStatus.PENDING]: "pendiente",
  [TaskStatus.ASSIGNED]: "asignado",
  [TaskStatus.IN_PROGRESS]: "en_progreso",
  [TaskStatus.BLOCKED]: "bloqueado",
  [TaskStatus.COMPLETED]: "completada",
  [TaskStatus.CANCELLED]: "cancelada",
}

export const TASK_STATUS_LEGACY_MAP: Record<string, TaskStatus> = {
  pendiente: TaskStatus.PENDING,
  asignado: TaskStatus.ASSIGNED,
  en_progreso: TaskStatus.IN_PROGRESS,
  bloqueado: TaskStatus.BLOCKED,
  completada: TaskStatus.COMPLETED,
  cancelada: TaskStatus.CANCELLED,
}

export const AlertStatus = {
  NEW: "new",
  ACKNOWLEDGED: "acknowledged",
  INVESTIGATING: "investigating",
  RESOLVED: "resolved",
  DISMISSED: "dismissed",
} as const
export type AlertStatus = (typeof AlertStatus)[keyof typeof AlertStatus]

export const SitrepStatus = {
  DRAFT: "draft",
  GENERATED: "generated",
  REVIEWED: "reviewed",
  APPROVED: "approved",
  EXPORTED: "exported",
  ARCHIVED: "archived",
} as const
export type SitrepStatus = (typeof SitrepStatus)[keyof typeof SitrepStatus]

export const Severity = {
  CRITICAL: "critico",
  HIGH: "alto",
  MEDIUM: "medio",
  LOW: "bajo",
  INFORMATIONAL: "informativo",
} as const
export type Severity = (typeof Severity)[keyof typeof Severity]

export const ResourceStatus = {
  AVAILABLE: "disponible",
  EN_ROUTE: "en_ruta",
  ASSIGNED: "asignado",
  OUT_OF_SERVICE: "fuera_servicio",
} as const
export type ResourceStatus = (typeof ResourceStatus)[keyof typeof ResourceStatus]

export const Priority = {
  HIGH: "alta",
  MEDIUM: "media",
  LOW: "baja",
} as const
export type Priority = (typeof Priority)[keyof typeof Priority]

export const SEVERITY_ORDER: Record<Severity, number> = {
  [Severity.CRITICAL]: 0,
  [Severity.HIGH]: 1,
  [Severity.MEDIUM]: 2,
  [Severity.LOW]: 3,
  [Severity.INFORMATIONAL]: 4,
}

export const SEVERITY_COLORS: Record<Severity, string> = {
  [Severity.CRITICAL]: "#EF4444",
  [Severity.HIGH]: "#F97316",
  [Severity.MEDIUM]: "#EAB308",
  [Severity.LOW]: "#3B82F6",
  [Severity.INFORMATIONAL]: "#6B7280",
}

export const SEVERITY_BG: Record<Severity, string> = {
  [Severity.CRITICAL]: "#EF444420",
  [Severity.HIGH]: "#F9731620",
  [Severity.MEDIUM]: "#EAB30820",
  [Severity.LOW]: "#3B82F620",
  [Severity.INFORMATIONAL]: "#6B728020",
}

export const STATUS_BADGE: Record<string, { label: string; colors: string }> = {
  // Incident
  [IncidentStatus.DETECTED]: { label: "Detectado", colors: "bg-blue-500/20 text-blue-400" },
  [IncidentStatus.CONFIRMED]: { label: "Confirmado", colors: "bg-green-500/20 text-green-400" },
  [IncidentStatus.ASSIGNED]: { label: "Asignado", colors: "bg-yellow-500/20 text-yellow-400" },
  [IncidentStatus.IN_PROGRESS]: { label: "En Progreso", colors: "bg-indigo-500/20 text-indigo-400" },
  [IncidentStatus.RESOLVED]: { label: "Resuelto", colors: "bg-emerald-500/20 text-emerald-400" },
  [IncidentStatus.CLOSED]: { label: "Cerrado", colors: "bg-gray-500/20 text-gray-400" },
  [IncidentStatus.DISCARDED]: { label: "Descartado", colors: "bg-red-500/20 text-red-400" },
  // Task
  [TaskStatus.PENDING]: { label: "Pendiente", colors: "bg-yellow-500/20 text-yellow-400" },
  [TaskStatus.BLOCKED]: { label: "Bloqueado", colors: "bg-red-500/20 text-red-400" },
  [TaskStatus.COMPLETED]: { label: "Completada", colors: "bg-green-500/20 text-green-400" },
  [TaskStatus.CANCELLED]: { label: "Cancelada", colors: "bg-gray-500/20 text-gray-400" },
  // Legacy
  nuevo: { label: "Nuevo", colors: "bg-blue-500/20 text-blue-400" },
  en_evaluacion: { label: "En Evaluación", colors: "bg-yellow-500/20 text-yellow-400" },
  confirmado: { label: "Confirmado", colors: "bg-green-500/20 text-green-400" },
  asignado: { label: "Asignado", colors: "bg-yellow-500/20 text-yellow-400" },
  pendiente: { label: "Pendiente", colors: "bg-yellow-500/20 text-yellow-400" },
  completada: { label: "Completada", colors: "bg-green-500/20 text-green-400" },
  cancelada: { label: "Cancelada", colors: "bg-gray-500/20 text-gray-400" },
  en_progreso: { label: "En Progreso", colors: "bg-indigo-500/20 text-indigo-400" },
  descartado: { label: "Descartado", colors: "bg-red-500/20 text-red-400" },
  cerrado: { label: "Cerrado", colors: "bg-gray-500/20 text-gray-400" },
  informativo: { label: "Informativo", colors: "bg-gray-500/20 text-gray-400" },
  // Resource
  disponible: { label: "Disponible", colors: "bg-green-500/20 text-green-400" },
  en_ruta: { label: "En Ruta", colors: "bg-yellow-500/20 text-yellow-400" },
  fuera_servicio: { label: "Fuera de Servicio", colors: "bg-red-500/20 text-red-400" },
  // Priority
  alta: { label: "Alta", colors: "bg-red-500/20 text-red-400" },
  media: { label: "Media", colors: "bg-yellow-500/20 text-yellow-400" },
  baja: { label: "Baja", colors: "bg-green-500/20 text-green-400" },
}
