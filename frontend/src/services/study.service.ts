import { api } from "../utils/api"

// Tipos de la API del módulo de estudio (/study). Ver backend/app/routes/study*.py.

export interface StudyStatus {
  enabled: boolean
  version: string
}

export interface StudyTemplateSummary {
  id: number
  codigo: string
  version: number
  titulo: string
  estado: "borrador" | "revisado" | "congelado"
  n_tareas: number
  n_registros: number
  n_informaciones: number
  /** true: se resuelve en los módulos de la plataforma y se evalúa solo. */
  integrada?: boolean
}

/** Detalle para el observador. Las claves de respuesta solo llegan con rol admin. */
export interface StudyTemplateDetail extends StudyTemplateSummary {
  escenario: string
  tareas: {
    orden: number; tipo: string; instruccion: string; modulo: string | null; guia: string | null
    clave_respuesta?: Record<string, unknown>
  }[]
  semillas: { clave: string; fuente: string; tipo: string; contenido: string }[]
  registros_requeridos: { clave: string; descripcion: string }[]
  informaciones_requeridas: { clave: string; descripcion: string; plazo_min: number }[]
}

export interface StudyParticipant {
  codigo: string
  perfil: "operador" | "oficial"
  grado: string | null
  activo: boolean
  /** Usuario de la plataforma con el que hace el postest. */
  usuario?: string | null
}

export interface StudySessionTaskView {
  id: number
  orden: number
  tipo: string
  perfil: string
  instruccion: string
  estado: string
  inicio: string | null
  fin: string | null
  duracion_seg: number | null
  correcta_final: boolean | null
  /** Solo el observador: correcta | incorrecta | incompleta | sin_evaluar. */
  evaluacion_auto?: string | null
  /** Solo el observador: valor esperado y obtenido de cada campo. */
  detalle_evaluacion?: Record<string, unknown> | null
  motivo_correccion?: string | null
  artefactos?: string[]
  /** Ejercicios de la plataforma: módulo donde se hace, acción esperada y cómo hacerla. */
  modulo?: string | null
  accion?: string | null
  guia?: string | null
  /** Alternativas de una consulta. Sin alternativas se responde con un número. */
  opciones?: string[] | null
}

export interface StudySessionRecordView {
  id: number
  clave: string
  descripcion: string
  fuente_origen: string
  integrado_final: boolean | null
  /** Solo el observador: criterio de integración, resultado automático y su detalle. */
  criterio?: Record<string, unknown>
  integrado_auto?: boolean | null
  detalle_integracion?: Record<string, unknown> | null
  motivo_correccion?: string | null
}

export interface StudySemilla {
  clave: string
  fuente: string
  tipo: string
  contenido: string
}

export interface StudySessionInfoView {
  id: number
  clave: string
  descripcion: string
  plazo_min: number
  minuto_disponible: number | null
  a_tiempo: boolean | null
  confirmado_por: string | null
  motivo_correccion?: string | null
}

export interface StudyContadores {
  total_tareas: number
  tarea_actual: number | null
  en_curso: boolean
  completadas: number
  incompletas: number
  /** null para el participante de un ejercicio de la plataforma. */
  correctas: number | null
  incorrectas: number | null
  informaciones_total: number
  informaciones_verificadas: number
}

export interface StudyParticipantSummary {
  participante_codigo: string
  fase: "pretest" | "postest"
  ejercicios_cerrados: number
  ejercicios_total: number
  tareas_finalizadas: number
}

export interface StudySessionView {
  id: number
  codigo: string
  template_id: number
  version: number
  fase: "pretest" | "postest"
  participante_codigo: string
  oficial_codigo: string | null
  observador: string | null
  modo_captura: "manual" | "sistema"
  estado: "preparada" | "en_curso" | "cerrada" | "anulada"
  demo: boolean
  region: string | null
  inicio: string | null
  fin: string | null
  notas?: string | null
  titulo?: string
  integrada?: boolean
  escenario?: string
  /** Solo el observador: alguna acción no se pudo registrar. */
  captura_fallida?: boolean | null
  /** Hora del servidor en el momento de la respuesta (solo en el detalle). */
  ahora?: string
  contadores?: StudyContadores
  semillas?: StudySemilla[]
  tareas?: StudySessionTaskView[]
  registros?: StudySessionRecordView[]
  infos?: StudySessionInfoView[]
}

export interface CreateStudySessionPayload {
  template_id: number
  fase: "pretest" | "postest"
  participante_codigo: string
  oficial_codigo?: string
  modo_captura: "manual" | "sistema"
  demo: boolean
  notas?: string
}

export interface ManualCapturePayload {
  tareas: { orden: number; inicio: string; fin: string; correcta: boolean }[]
  registros: { clave: string; integrado: boolean }[]
  informaciones: { clave: string; minuto_disponible: number | null }[]
}

export const studyService = {
  resultsExercises: () => api.get<{ items: StudyResultadoEjercicio[] }>("/study/results/exercises"),

  resultsSummary: () => api.get<StudyResumen>("/study/results/summary"),

  resultsProgress: () => api.get<StudyProgreso>("/study/results/progress"),

  resultsSession: (id: number) => api.get<StudyResultadoSesion>(`/study/results/sessions/${id}`),

  downloadCsv: (formato: "ancho" | "largo" | "tareas") =>
    api.downloadFile(`/study/export/${formato}.csv`, `estudio_${formato}.csv`),

  status: () => api.get<StudyStatus>("/study/status"),

  templates: () => api.get<StudyTemplateSummary[]>("/study/templates"),

  template: (id: number) => api.get<StudyTemplateDetail>(`/study/templates/${id}`),

  /** Congelar es definitivo: el ejercicio ya no se puede editar. */
  freezeTemplate: (id: number) => api.post<unknown>(`/study/templates/${id}/freeze`),

  participants: () => api.get<StudyParticipant[]>("/study/participants"),

  createSession: (data: CreateStudySessionPayload) =>
    api.post<StudySessionView>("/study/sessions", data),

  getSession: (id: number) => api.get<StudySessionView>(`/study/sessions/${id}`),

  loadManual: (id: number, data: ManualCapturePayload) =>
    api.post<StudySessionView>(`/study/sessions/${id}/manual`, data),

  close: (id: number) => api.post<StudySessionView>(`/study/sessions/${id}/close`),

  listSessions: (fase?: "pretest" | "postest") =>
    api.get<StudySessionView[]>(`/study/sessions${fase ? `?fase=${fase}` : ""}`),

  start: (id: number) => api.post<StudySessionView>(`/study/sessions/${id}/start`),

  startTask: (sesionId: number, tareaId: number) =>
    api.post<StudySessionView>(`/study/sessions/${sesionId}/tasks/${tareaId}/start`),

  finishTask: (sesionId: number, tareaId: number, data: { incompleta: boolean; motivo?: string; respuesta?: string }) =>
    api.post<StudySessionView>(`/study/sessions/${sesionId}/tasks/${tareaId}/finish`, data),

  /** Sesión que debe hacer el usuario actual, o null. */
  mySession: () => api.get<StudySessionView | null>("/study/my-session"),

  createParticipant: (data: { codigo: string; perfil: "operador" | "oficial"; usuario?: string }) =>
    api.post<StudyParticipant>("/study/participants", data),

  linkParticipant: (codigo: string, usuario: string) =>
    api.put<StudyParticipant>(`/study/participants/${codigo}/usuario`, { usuario }),

  voidSession: (id: number, motivo: string) =>
    api.post<StudySessionView>(`/study/sessions/${id}/void`, { motivo }),

  overrideInfo: (sesionId: number, infoId: number, data: { a_tiempo: boolean; motivo: string }) =>
    api.patch<StudySessionView>(`/study/sessions/${sesionId}/infos/${infoId}/override`, data),

  overrideTarea: (sesionId: number, tareaId: number, data: { correcta_final: boolean; motivo: string }) =>
    api.patch<StudySessionView>(`/study/sessions/${sesionId}/tasks/${tareaId}/override`, data),

  overrideRegistro: (sesionId: number, registroId: number, data: { integrado_final: boolean; motivo: string }) =>
    api.patch<StudySessionView>(`/study/sessions/${sesionId}/records/${registroId}/override`, data),

  participantSummary: (codigo: string, fase: "pretest" | "postest" = "postest") =>
    api.get<StudyParticipantSummary>(`/study/participants/${codigo}/resumen?fase=${fase}`),
}

/** Valores oficiales de un ejercicio en una fase (cálculo agregado). Los NULL son «—». */
export interface StudyResultadoEjercicio {
  template_id: number
  ejercicio: string
  version: number
  fase: "pretest" | "postest"
  registro_min: number | null
  integracion_pct: number | null
  consulta_min: number | null
  disponibilidad_pct: number | null
  n_sesiones: number
  n_tareas_registro_correctas: number
  n_consultas_correctas: number
  n_tareas_incorrectas: number
  n_tareas_incompletas: number
  n_registros_requeridos: number
  n_registros_integrados: number
  n_informaciones: number
  n_informaciones_a_tiempo: number
  demo: boolean
  calculado_en: string | null
}

export interface StudyResumenIndicador {
  pretest: number | null
  postest: number | null
  variacion_pct: number | null
}

export interface StudyResumen {
  registro_min: StudyResumenIndicador
  integracion_pct: StudyResumenIndicador
  consulta_min: StudyResumenIndicador
  disponibilidad_pct: StudyResumenIndicador
  n_ejercicios: { pretest: number; postest: number }
  pares_completos: number
  demo: boolean
}

export interface StudyProgreso {
  previstas: number
  realizadas: number
  participantes: string[]
  ejercicios: {
    ejercicio: string
    version: number
    celdas: Record<"pretest" | "postest", Record<string, string>>
  }[]
}

export interface StudyResultadoSesion {
  sesion: StudySessionView
  indicadores: Record<"registro_min" | "integracion_pct" | "consulta_min" | "disponibilidad_pct", number | null>
}
