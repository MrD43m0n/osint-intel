from enum import Enum


class IncidentStatus(str, Enum):
    DRAFT = "draft"
    DETECTED = "detected"
    CONFIRMED = "confirmed"
    ASSIGNED = "assigned"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"
    CLOSED = "closed"
    DISCARDED = "discarded"


INCIDENT_STATUS_LEGACY_MAP = {
    "nuevo": IncidentStatus.DETECTED,
    "en_evaluacion": IncidentStatus.ASSIGNED,
    "undero_review": IncidentStatus.ASSIGNED,
    "confirmado": IncidentStatus.CONFIRMED,
    "asignado": IncidentStatus.ASSIGNED,
    "en_progreso": IncidentStatus.IN_PROGRESS,
    "descartado": IncidentStatus.DISCARDED,
    "cerrado": IncidentStatus.CLOSED,
}

INCIDENT_STATUS_REVERSE_MAP = {v: k for k, v in INCIDENT_STATUS_LEGACY_MAP.items()}

INCIDENT_STATUS_TRANSITIONS = {
    IncidentStatus.DRAFT: [IncidentStatus.DETECTED, IncidentStatus.DISCARDED],
    IncidentStatus.DETECTED: [IncidentStatus.CONFIRMED, IncidentStatus.DISCARDED, IncidentStatus.ASSIGNED],
    IncidentStatus.CONFIRMED: [IncidentStatus.ASSIGNED, IncidentStatus.DISCARDED],
    IncidentStatus.ASSIGNED: [IncidentStatus.IN_PROGRESS, IncidentStatus.DISCARDED],
    IncidentStatus.IN_PROGRESS: [IncidentStatus.RESOLVED, IncidentStatus.DISCARDED],
    IncidentStatus.RESOLVED: [IncidentStatus.CLOSED],
    IncidentStatus.CLOSED: [],
    IncidentStatus.DISCARDED: [],
}


class TaskStatus(str, Enum):
    PENDING = "pending"
    ASSIGNED = "assigned"
    IN_PROGRESS = "in_progress"
    BLOCKED = "blocked"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


TASK_STATUS_LEGACY_MAP = {
    "pendiente": TaskStatus.PENDING,
    "asignado": TaskStatus.ASSIGNED,
    "en_progreso": TaskStatus.IN_PROGRESS,
    "bloqueado": TaskStatus.BLOCKED,
    "completada": TaskStatus.COMPLETED,
    "cancelada": TaskStatus.CANCELLED,
}

TASK_STATUS_REVERSE_MAP = {
    TaskStatus.PENDING: "pendiente",
    TaskStatus.ASSIGNED: "asignado",
    TaskStatus.IN_PROGRESS: "en_progreso",
    TaskStatus.BLOCKED: "bloqueado",
    TaskStatus.COMPLETED: "completada",
    TaskStatus.CANCELLED: "cancelada",
}


class AlertStatus(str, Enum):
    NEW = "new"
    ACKNOWLEDGED = "acknowledged"
    INVESTIGATING = "investigating"
    RESOLVED = "resolved"
    DISMISSED = "dismissed"


class SitrepStatus(str, Enum):
    DRAFT = "draft"
    GENERATED = "generated"
    REVIEWED = "reviewed"
    APPROVED = "approved"
    EXPORTED = "exported"
    ARCHIVED = "archived"


class Severity(str, Enum):
    CRITICAL = "critico"
    HIGH = "alto"
    MEDIUM = "medio"
    LOW = "bajo"
    INFORMATIONAL = "informativo"


SEVERITY_ORDER = {
    Severity.CRITICAL: 0,
    Severity.HIGH: 1,
    Severity.MEDIUM: 2,
    Severity.LOW: 3,
    Severity.INFORMATIONAL: 4,
}


class ResourceStatus(str, Enum):
    AVAILABLE = "disponible"
    EN_ROUTE = "en_ruta"
    ASSIGNED = "asignado"
    OUT_OF_SERVICE = "fuera_servicio"


class Priority(str, Enum):
    HIGH = "alta"
    MEDIUM = "media"
    LOW = "baja"
